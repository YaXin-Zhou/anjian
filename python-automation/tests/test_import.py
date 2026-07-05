"""Excel导入测试。"""
from excel_importer.parser import parse_excel, format_case_number


def test_format_case_number():
    result = format_case_number("TEST", "B001", 5)
    assert "TEST" in result
    assert "B001" in result
    assert "0005" in result
