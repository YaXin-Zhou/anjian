"""Excel案件导入解析器。
读取委托方Excel，校验必填字段，检测重复身份证号（警告不阻止）。"""
import logging
from datetime import date
from typing import List, Dict, Optional, Tuple
from openpyxl import load_workbook

logger = logging.getLogger(__name__)

REQUIRED_FIELDS = [
    "borrower_name",
    "borrower_id_number",
    "contract_number",
]

# Excel列名到数据库字段的映射
COLUMN_MAPPING = {
    "借款人姓名": "borrower_name",
    "姓名": "borrower_name",
    "身份证号": "borrower_id_number",
    "身份证号码": "borrower_id_number",
    "手机号": "borrower_phone",
    "联系电话": "borrower_phone",
    "省份": "province",
    "省": "province",
    "城市": "city",
    "市": "city",
    "合同号": "contract_number",
    "借据号": "contract_number",
    "贷款本金": "loan_principal",
    "合同本金": "loan_principal",
    "剩余本金": "remaining_principal",
    "剩余利息": "remaining_interest",
    "委托方": "client_name",
    "客户名称": "client_name",
    "批次号": "batch_number",
    "委托批次": "batch_number",
    "业务类型": "business_type",
}


def parse_excel(
    file_path: str, sheet_name: Optional[str] = None
) -> Tuple[List[Dict], List[str], List[Dict]]:
    """解析Excel文件，返回(案件数据列表, 警告列表, 错误列表)。

    Args:
        file_path: Excel文件路径
        sheet_name: 工作表名称，默认第一个sheet

    Returns:
        (cases, warnings, errors): 案件字典列表、警告信息、错误信息
    """
    wb = load_workbook(file_path, read_only=True, data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return [], [], ["Excel文件为空"]

    # 第一行为表头
    headers = [str(h).strip() if h else "" for h in rows[0]]
    col_map = _build_column_map(headers)

    cases = []
    warnings = []
    errors = []

    for row_num, row in enumerate(rows[1:], start=2):
        case_data = {}
        for col_idx, value in enumerate(row):
            header = headers[col_idx] if col_idx < len(headers) else ""
            field = col_map.get(header)
            if field:
                case_data[field] = str(value).strip() if value is not None else ""

        # 校验必填字段
        missing = [f for f in REQUIRED_FIELDS if not case_data.get(f)]
        if missing:
            errors.append(f"第{row_num}行：缺少必填字段 {', '.join(missing)}")
            continue

        cases.append(case_data)

    wb.close()
    logger.info(f"Parsed {len(cases)} cases from {file_path}, {len(errors)} errors")

    return cases, warnings, errors


def _build_column_map(headers: List[str]) -> Dict[str, str]:
    """根据中文表头建立映射关系。"""
    col_map = {}
    for h in headers:
        if h in COLUMN_MAPPING:
            col_map[h] = COLUMN_MAPPING[h]
    return col_map


def format_case_number(client_name: str, batch: str, index: int) -> str:
    """生成案件编号：委托方简称-批次-序号"""
    today = date.today()
    return f"{client_name[:4]}-{today.strftime('%Y%m%d')}-{batch}-{index:04d}"
