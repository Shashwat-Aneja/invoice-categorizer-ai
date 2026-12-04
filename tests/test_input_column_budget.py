from io import StringIO,BytesIO
import pytest
import categorize_invoices as m

@pytest.mark.parametrize('binary',[False,True])
def test_header_column_budget_precedes_body_scan_and_restores_stream(binary,monkeypatch):
    raw='a,b,c\n"unfinished';source=BytesIO(raw.encode()) if binary else StringIO(raw)
    monkeypatch.setattr(m.pd,'read_csv',lambda *a,**kw:pytest.fail('must reject before pandas'))
    with pytest.raises(ValueError,match='column limit'):m._read_csv_input(source,max_columns=2)
    assert source.tell()==0 and not source.closed

def test_column_admission_allows_boundary_and_composes_with_header_trimming():
    frame=m._read_csv_input(StringIO(' a , b \n1,2\n'),max_columns=2,strip_headers=True)
    assert frame.columns.tolist()==['a','b'] and frame.iloc[0].tolist()==[1,2]

@pytest.mark.parametrize('limit',[0,True,10001,'2'])
def test_invalid_budget_rejected_before_open(limit):
    with pytest.raises(ValueError,match='max_columns'):m._read_csv_input('missing.csv',max_columns=limit)

def test_url_admission_fails_before_pandas_network_io(monkeypatch):
    monkeypatch.setattr(m.pd,'read_csv',lambda *a,**kw:pytest.fail('no network'))
    with pytest.raises(ValueError,match='local path'):m._read_csv_input('https://example.invalid/input.csv',max_columns=2)


def test_invoice_cli_combines_extensionless_compression_schema_admission_and_exact_totals(tmp_path,capsys):
    import gzip,hashlib,json
    source=tmp_path/'supplier.bin';raw=b' description ; supplied_amount ; id \nOffice rent;1,25;001\nOffice rent;2,50;NA\n';source.write_bytes(gzip.compress(raw))
    args=[str(source),'--input-compression','gzip','--max-input-columns','3','--strip-headers','--delimiter',';','--decimal',',','--rename-column','supplied_amount=amount','--id-column','id','--amount-column','amount','--expect-input-sha256',hashlib.sha256(raw).hexdigest(),'--max-input-bytes','1024','--json']
    assert m.main(args)==0
    assert json.loads(capsys.readouterr().out)['amount_totals'][0]['total_amount']=='3.75'
