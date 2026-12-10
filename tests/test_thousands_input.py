from io import StringIO, BytesIO
import gzip,hashlib
import pytest
import categorize_invoices as m

@pytest.mark.parametrize('sep,token', [(',', '1,234.5'),('.', '1.234,5'),(' ', '1 234.5'),("'", "1'234.5")])
def test_grouped_numeric_input_composes_with_schema_and_projection(sep,token):
    decimal=',' if sep=='.' else '.'
    frame=m._read_csv_input(StringIO(' AMOUNT ;discard\n'+token+';ignored\n'),delimiter=';',decimal=decimal,thousands=sep,strip_headers=True,casefold_headers=True,input_columns=['amount'],column_map={'amount':'total'},expected_columns=[' AMOUNT ','discard'])
    assert frame.columns.tolist()==['total'] and frame.total.tolist()==[1234.5]

@pytest.mark.parametrize('separator',[True,1,'','xx','\t','\x00'])
def test_grouping_policy_is_admitted_before_open(separator,monkeypatch):
    monkeypatch.setattr(m,'_local_csv_source',lambda *a,**kw:pytest.fail('must reject policy before open'))
    with pytest.raises(ValueError,match='thousands'):m._read_csv_input('missing.csv',thousands=separator)

def test_grouping_must_differ_from_decimal():
    with pytest.raises(ValueError,match='must differ'):m._read_csv_input('missing.csv',thousands='.')

def test_grouping_default_preserves_text():
    assert m._read_csv_input(StringIO('amount\n"1,234"\n')).amount.tolist()==['1,234']

def test_grouping_composes_with_compressed_byte_and_digest_admission(tmp_path):
    raw=b'amount\n"1,234"\n';path=tmp_path/'input.csv.gz';path.write_bytes(gzip.compress(raw))
    frame=m._read_csv_input(path,thousands=',',max_bytes=len(raw),expected_sha256=hashlib.sha256(raw).hexdigest())
    assert frame.amount.tolist()==[1234]

def test_cli_forwards_grouping_to_actual_pandas(tmp_path,monkeypatch):
    path=tmp_path/'input.csv';path.write_text('amount\n"1,234"\n')
    original=m.pd.read_csv;seen=[]
    def read(*a,**kw):
        frame=original(*a,**kw);seen.append(frame.amount.tolist());return frame
    monkeypatch.setattr(m.pd,'read_csv',read)
    try:m.main([str(path),'--thousands',','])
    except SystemExit:pass
    assert seen==[[1234]]

@pytest.mark.parametrize('grouping,decimal,amount', [(',', '.', '9,007,199,254,740,993.01'),('.', ',', '9.007.199.254.740.993,01')])
def test_public_invoice_totals_preserve_exact_grouped_amounts_and_ids(tmp_path,capsys,grouping,decimal,amount):
    import json
    source=tmp_path/'invoices.csv';output=tmp_path/'categorized.csv'
    source.write_text('invoice_id;description;amount\n00,007;Office rent;'+amount+'\n')
    assert m.main([str(source),'--delimiter',';','--thousands',grouping,'--decimal',decimal,'--amount-column','amount','--id-column','invoice_id','--json','--output',str(output)])==0
    report=json.loads(capsys.readouterr().out)
    assert report['amount_totals'][0]['total_amount']=='9007199254740993.01'
    saved=m.pd.read_csv(output,dtype=str)
    assert saved.amount.tolist()==[amount] and saved.invoice_id.tolist()==['00,007']

def test_grouping_does_not_reinterpret_existing_numeric_decimal_values():
    from decimal import Decimal
    frame=m.pd.DataFrame({'category':['Rent','Rent'],'amount':[1000.25,Decimal('2000.50')]})
    totals=m.summarize_category_amounts(frame,thousands='.',decimal=',')
    assert totals[0]['total_amount']==Decimal('3000.75')
