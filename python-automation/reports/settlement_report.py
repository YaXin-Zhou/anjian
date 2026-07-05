"""对账报表生成。
两条对账线：
1. 跟甲方对账：按委托方/批次/业务类型/省份/回款日期汇总
2. 跟律师对账：按主办律师/回款日期汇总个人业绩
"""
import logging
from datetime import date
from typing import Optional
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from database import get_session

logger = logging.getLogger(__name__)

HEADER_FONT = Font(name="微软雅黑", bold=True, size=11)
HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_FONT_WHITE = Font(name="微软雅黑", bold=True, size=11, color="FFFFFF")
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def generate_client_report(
    output_path: str,
    client_name: Optional[str] = None,
    batch_number: Optional[str] = None,
    business_type: Optional[str] = None,
    province: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    """生成甲方对账报表（回款总额和明细）。"""
    session = get_session()
    try:
        params = {}
        conditions = ["p.status = 'confirmed'"]

        if client_name:
            conditions.append("c.client_name = :client_name")
            params["client_name"] = client_name
        if batch_number:
            conditions.append("c.batch_number = :batch_number")
            params["batch_number"] = batch_number
        if business_type:
            conditions.append("c.business_type = :business_type")
            params["business_type"] = business_type
        if province:
            conditions.append("c.province = :province")
            params["province"] = province
        if start_date:
            conditions.append("p.payment_date >= :start_date")
            params["start_date"] = start_date
        if end_date:
            conditions.append("p.payment_date <= :end_date")
            params["end_date"] = end_date

        where = " AND ".join(conditions)
        rows = session.execute(
            f"""
            SELECT c.client_name, c.batch_number, c.business_type, c.province,
                   c.case_number, c.borrower_name, c.contract_number,
                   p.payment_amount, p.payment_date, p.payment_method,
                   u.display_name AS confirmed_by_name
            FROM payments p
            JOIN cases c ON p.case_id = c.id
            LEFT JOIN users u ON p.confirmed_by = u.id
            WHERE {where}
            ORDER BY c.client_name, c.batch_number, p.payment_date
            """,
            params,
        ).fetchall()

        wb = Workbook()
        ws = wb.active
        ws.title = "甲方对账报表"

        headers = [
            "委托方", "批次号", "业务类型", "省份", "案件号",
            "借款人", "合同号", "回款金额", "回款日期", "回款方式", "确认人",
        ]
        _write_header(ws, headers)

        for i, row in enumerate(rows, start=2):
            for j, val in enumerate(row, start=1):
                cell = ws.cell(row=i, column=j, value=val)
                cell.border = THIN_BORDER
                if j == 8:  # 金额列右对齐
                    cell.alignment = Alignment(horizontal="right")
                    cell.number_format = '#,##0.00'

        # 汇总行
        total_row = len(rows) + 2
        ws.cell(row=total_row, column=7, value="合计").font = Font(bold=True)
        total_cell = ws.cell(row=total_row, column=8)
        total_cell.value = sum(float(r[7]) for r in rows if r[7])
        total_cell.font = Font(bold=True)
        total_cell.number_format = '#,##0.00'

        _auto_width(ws)
        wb.save(output_path)
        logger.info(f"Client report saved to {output_path}, {len(rows)} rows")

    finally:
        session.close()


def generate_lawyer_report(
    output_path: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    """生成律师对账报表（个人回款业绩）。"""
    session = get_session()
    try:
        params = {}
        conditions = ["p.status = 'confirmed'"]

        if start_date:
            conditions.append("p.payment_date >= :start_date")
            params["start_date"] = start_date
        if end_date:
            conditions.append("p.payment_date <= :end_date")
            params["end_date"] = end_date

        where = " AND ".join(conditions)
        rows = session.execute(
            f"""
            SELECT u.display_name AS lawyer_name,
                   COUNT(DISTINCT c.id) AS case_count,
                   COUNT(p.id) AS payment_count,
                   COALESCE(SUM(p.payment_amount), 0) AS total_amount
            FROM payments p
            JOIN cases c ON p.case_id = c.id
            JOIN users u ON c.assigned_lawyer_id = u.id
            WHERE {where}
            GROUP BY u.id, u.display_name
            ORDER BY total_amount DESC
            """,
            params,
        ).fetchall()

        wb = Workbook()
        ws = wb.active
        ws.title = "律师对账报表"

        headers = ["主办律师", "案件数", "回款笔数", "回款总额"]
        _write_header(ws, headers)

        for i, row in enumerate(rows, start=2):
            for j, val in enumerate(row, start=1):
                cell = ws.cell(row=i, column=j, value=val)
                cell.border = THIN_BORDER
                if j == 4:
                    cell.number_format = '#,##0.00'

        # 汇总
        total_row = len(rows) + 2
        ws.cell(row=total_row, column=3, value="合计").font = Font(bold=True)
        total_cell = ws.cell(row=total_row, column=4)
        total_cell.value = sum(float(r[3]) for r in rows if r[3])
        total_cell.font = Font(bold=True)
        total_cell.number_format = '#,##0.00'

        _auto_width(ws)
        wb.save(output_path)
        logger.info(f"Lawyer report saved to {output_path}, {len(rows)} rows")

    finally:
        session.close()


def _write_header(ws, headers):
    for j, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=j, value=h)
        cell.font = HEADER_FONT_WHITE
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER


def _auto_width(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 40)
