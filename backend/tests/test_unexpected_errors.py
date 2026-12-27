"""An error no handler expected still answers with JSON and CORS headers, and logs the traceback."""

import logging

from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.adapters.http.errors import UNEXPECTED_DETAIL
from app.main import app

boom = APIRouter()


@boom.get('/__test__/boom')
def explode() -> None:
    raise RuntimeError('database fell over')


app.include_router(boom)
client = TestClient(app, raise_server_exceptions=False)


def test_unexpected_error_is_json_with_cors_and_logged(caplog) -> None:
    with caplog.at_level(logging.ERROR, logger='app.errors'):
        response = client.get('/__test__/boom', headers={'Origin': 'http://localhost:5173'})
    assert response.status_code == 500
    assert response.json() == {'detail': UNEXPECTED_DETAIL}
    assert 'database fell over' not in response.text
    assert response.headers.get('access-control-allow-origin') == 'http://localhost:5173'
    assert any('Unhandled error on GET /__test__/boom' in record.getMessage() for record in caplog.records)
    assert any(record.exc_info for record in caplog.records)


def test_expected_errors_are_unchanged() -> None:
    assert client.get('/api/v1/experiences/99999999').json() == {'detail': 'Experience not found'}
    assert client.get('/api/v1/experiences/abc').status_code == 422
