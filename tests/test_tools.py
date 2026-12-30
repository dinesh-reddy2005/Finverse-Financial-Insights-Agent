from agent.tools import create_financial_report, query_financial_data, search_finverse_knowledge

def test_report_requires_findings():
    result = create_financial_report.invoke({"title": "Test", "findings": ""})
    assert "not created" in result.lower()

def test_report_formats_findings():
    result = create_financial_report.invoke({"title": "Test report", "findings": "Transaction count: 12"})
    assert "# Test report" in result
    assert "Transaction count: 12" in result

def test_mysql_rejects_unknown_metric():
    result = query_financial_data.invoke({"metric": "drop_table", "table": "transactions"})
    assert "Unsupported metric" in result

def test_mysql_rejects_unapproved_table():
    result = query_financial_data.invoke({"metric": "transaction_count", "table": "users"})
    assert "not allowed" in result.lower()
