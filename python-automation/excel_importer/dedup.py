"""身份证号重复检测。
检测同一身份证号或同一合同号是否已有案件记录，生成警告但不阻止录入。"""
import logging
from typing import List, Tuple
from database import get_session
from models.case import Case
from sqlalchemy import or_

logger = logging.getLogger(__name__)


def check_duplicates(
    cases_data: List[dict],
) -> Tuple[List[dict], List[str]]:
    """批量检查重复，返回(案件数据+警告标记, 全局警告列表)。

    检测规则：
    1. 同一身份证号已有历史案件 -> 警告"该客户曾有案件"
    2. 同一合同号已有历史案件 -> 警告"该合同号已存在"
    3. 同一批次内身份证号重复 -> 警告"批次内重复"
    """
    session = get_session()
    warnings = []

    try:
        # 提取所有身份证号和合同号
        id_numbers = [c.get("borrower_id_number", "") for c in cases_data if c.get("borrower_id_number")]
        contract_numbers = [c.get("contract_number", "") for c in cases_data if c.get("contract_number")]

        # 查询数据库中已有的
        existing_ids = set()
        existing_contracts = set()

        if id_numbers:
            result = (
                session.query(Case.borrower_id_number)
                .filter(Case.borrower_id_number.in_(id_numbers))
                .all()
            )
            existing_ids = {r[0] for r in result}

        if contract_numbers:
            result = (
                session.query(Case.contract_number)
                .filter(Case.contract_number.in_(contract_numbers))
                .all()
            )
            existing_contracts = {r[0] for r in result}

        # 批次内去重
        batch_id_counts = {}
        batch_contract_counts = {}
        for c in cases_data:
            id_no = c.get("borrower_id_number", "")
            contract = c.get("contract_number", "")
            if id_no:
                batch_id_counts[id_no] = batch_id_counts.get(id_no, 0) + 1
            if contract:
                batch_contract_counts[contract] = batch_contract_counts.get(contract, 0) + 1

        # 标记每个案件
        for i, case in enumerate(cases_data):
            case_warnings = []
            id_no = case.get("borrower_id_number", "")
            contract = case.get("contract_number", "")

            if id_no in existing_ids:
                msg = f"客户 {case.get('borrower_name', '')} (身份证{id_no}) 曾有历史案件"
                case_warnings.append(msg)
                warnings.append(f"第{i+2}行: {msg}")

            if contract in existing_contracts:
                msg = f"合同号 {contract} 已存在"
                case_warnings.append(msg)
                warnings.append(f"第{i+2}行: {msg}")

            if batch_id_counts.get(id_no, 0) > 1:
                msg = f"身份证号 {id_no} 在本批次内重复出现{batch_id_counts[id_no]}次"
                if msg not in case_warnings:
                    case_warnings.append(msg)

            if batch_contract_counts.get(contract, 0) > 1:
                msg = f"合同号 {contract} 在本批次内重复出现{batch_contract_counts[contract]}次"
                if msg not in case_warnings:
                    case_warnings.append(msg)

            case["_warnings"] = case_warnings
            case["_has_duplicate"] = len(case_warnings) > 0

        logger.info(f"Dedup check: {len(warnings)} warnings for {len(cases_data)} cases")
        return cases_data, warnings

    finally:
        session.close()
