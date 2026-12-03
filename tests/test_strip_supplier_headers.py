from io import StringIO
import pytest
import categorize_invoices as m

def test_trimming_precedes_alias_mapping_and_literal_identifier_conversion():
    frame=m._read_csv_input(StringIO(' supplier_id , value \n001,1\nNA,2\n'),strip_headers=True,column_map={'supplier_id':'id'},converters={"id":lambda value:"__id__"+value})
    assert frame.columns.tolist()==['id','value'] and frame.id.tolist()==["__id__001","__id__NA"]

def test_trim_collisions_fail_instead_of_pandas_mangling_names():
    with pytest.raises(ValueError,match='duplicate'):m._read_csv_input(StringIO('a, a \n1,2\n'),strip_headers=True)

def test_default_retains_literal_names():
    assert m._read_csv_input(StringIO(' a ,b\n1,2\n')).columns.tolist()==[' a ','b']

def test_invalid_flag_fails_before_source_open():
    with pytest.raises(ValueError,match='strip_headers'):m._read_csv_input('missing.csv',strip_headers='yes')

def test_cli_exposes_supplier_header_option(capsys):
    with pytest.raises(SystemExit) as exc:m.main(['--help'])
    assert exc.value.code==0 and '--strip-headers' in capsys.readouterr().out


def test_invoice_cli_trims_before_aliases_and_exact_decimal_totals(tmp_path,capsys):
    import json
    source=tmp_path/'input.csv'
    source.write_text(' description ; supplier_id ; supplied_amount \nOffice rent;001;1,25\nOffice rent;NA;2,50\n')
    assert m.main([str(source),'--strip-headers','--delimiter',';','--decimal',',','--rename-column','supplier_id=id','--rename-column','supplied_amount=amount','--id-column','id','--amount-column','amount','--json'])==0
    assert json.loads(capsys.readouterr().out)['amount_totals'][0]['total_amount']=='3.75'


@pytest.mark.parametrize('url',['https://example.invalid/input.csv','s3://example/input.csv'])
def test_header_stripping_rejects_uninspectable_urls_before_network(url,monkeypatch):
    monkeypatch.setattr(m.pd,'read_csv',lambda *a,**kw:pytest.fail('must reject before pandas network I/O'))
    with pytest.raises(ValueError,match='local path or seekable'):m._read_csv_input(url,strip_headers=True)
