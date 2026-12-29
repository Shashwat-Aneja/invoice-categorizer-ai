import pandas as pd
from categorize_invoices import process_invoice_file
def test_opt_in_export_escapes_formula_text_without_changing_source(tmp_path):
    source=tmp_path/'in.csv';pd.DataFrame({'description':['=2+2','plain'],'amount':[1,2]}).to_csv(source,index=False)
    out=tmp_path/'out.csv'
    assert process_invoice_file(source,out,escape_formulas=True)==0
    assert pd.read_csv(out)['description'].tolist()==["'=2+2",'plain']
    assert pd.read_csv(source)['description'].iloc[0]=='=2+2'


def test_formula_like_column_headers_are_escaped():
    import csv
    import io

    from categorize_invoices import escape_csv_formulas

    source = pd.DataFrame({"=1+1": [2], " @SUM(1)": ["+text"], "plain": [-4]})
    escaped = escape_csv_formulas(source)
    rows = list(csv.reader(io.StringIO(escaped.to_csv(index=False))))
    assert rows == [["'=1+1", "' @SUM(1)", "plain"], ["2", "'+text", "-4"]]
    assert source.columns.tolist() == ["=1+1", " @SUM(1)", "plain"]
    assert source.iloc[0, 1] == "+text"


def test_escaped_header_collision_is_rejected():
    import pytest
    from categorize_invoices import escape_csv_formulas

    source = pd.DataFrame([[1, 2]], columns=["=1", "'=1"])
    with pytest.raises(ValueError, match="duplicate column names"):
        escape_csv_formulas(source)
