from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from test_a2 import local, imported, allocated


def test_dossier_list_and_server_availability(local):
    client, _, _ = local
    v, _ = allocated(client)
    response = client.get('/api/v1/dossiers')
    assert response.status_code == 200
    assert response.json()['dossiers'][0]['id'] == v['dossier']['id']
    assert v['disponibilites']['paiements'] == {'B01':0,'B02':0,'B03':40000}
    assert v['disponibilites']['factures']['P02'] == 100000


def test_static_build_without_private_files(local):
    client, _, _ = local
    root=Path(__file__).resolve().parents[1]
    if not (root/'frontend/dist/index.html').is_file():
        pytest.skip('Compiler frontend avant la recette de distribution')
    response=client.get('/')
    assert response.status_code == 200 and 'lang="fr"' in response.text
    for path in ['/data/atelier.sqlite3','/fixtures/resultats-attendus.json','/docs/sources/guide-comptable-ln-in.docx','/../pyproject.toml']:
        assert client.get(path).status_code == 404
    # Le corrigé ne doit jamais être incorporé au bundle participant.
    for file in (root/'frontend/dist/assets').glob('*.js'):
        assert 'relecteur-test' not in file.read_text(encoding='utf-8')
        assert 'resultats-attendus' not in file.read_text(encoding='utf-8')
