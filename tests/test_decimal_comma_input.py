from io import StringIO
import pytest
import categorize_invoices as m

def test_decimal_comma_with_supplier_mapping_and_literal_ids():
    frame=m._read_csv_input(StringIO('supplier_id;amount\n001;1,25\nNA;2,5\n'),delimiter=';',decimal=',',column_map={'supplier_id':'id'},converters={"id":lambda value:"__id__"+value})
    assert frame.amount.tolist()==[1.25,2.5] and frame.id.tolist()==["__id__001","__id__NA"]

@pytest.mark.parametrize('decimal',[None,'','xx',';'])
def test_invalid_decimal_is_rejected_before_open(decimal):
    with pytest.raises(ValueError,match='decimal'):m._read_csv_input('missing.csv',decimal=decimal)

def test_cli_exposes_decimal_dialect_option(capsys):
    with pytest.raises(SystemExit) as exc:m.main(['--help'])
    assert exc.value.code==0 and '--decimal' in capsys.readouterr().out


def test_invoice_cli_keeps_exact_decimal_amounts_and_original_export(tmp_path,capsys):
    import json
    import pandas as pd
    source=tmp_path/'input.csv';out=tmp_path/'output.csv'
    source.write_text('description;id;supplier\nOffice rent;001;123456789012345678901234567890,10\nOffice rent;NA;0,20\n')
    assert m.main([str(source),'--delimiter',';','--decimal',',','--rename-column','supplier=amount','--id-column','id','--amount-column','amount','--json','--output',str(out)])==0
    report=json.loads(capsys.readouterr().out)
    assert report['amount_totals'][0]['total_amount']=='123456789012345678901234567890.30'
    exported=pd.read_csv(out,dtype=str,keep_default_na=False)
    assert exported.id.tolist()==['001','NA'] and exported.amount.tolist()==['123456789012345678901234567890,10','0,20']


def test_direct_totals_support_decimal_comma_without_float_round_trip():
    import pandas as pd
    from decimal import Decimal
    totals=m.summarize_category_amounts(pd.DataFrame({'category':['Rent','Rent'],'amount':['0,000000000000000000000000000001','0,000000000000000000000000000002']}),decimal=',')
    assert totals[0]['total_amount']==Decimal('0.000000000000000000000000000003')
