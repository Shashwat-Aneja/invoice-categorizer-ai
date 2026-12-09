import pytest
import categorize_invoices as m

@pytest.mark.parametrize('name',['keep_na_text','strip_headers','skip_initial_space'])
@pytest.mark.parametrize('value',[None,0,[],"false"])
def test_public_ingestion_rejects_invalid_policy_before_open(name,value,monkeypatch,capsys):
    monkeypatch.setattr(m,'_local_csv_source',lambda *a,**kw:pytest.fail('must reject before opening input'))
    assert m.process_invoice_file('missing.csv',**{name:value}) == 1
    assert name in capsys.readouterr().out
