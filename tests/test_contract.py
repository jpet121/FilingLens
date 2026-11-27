from fastapi.testclient import TestClient
from openapi_spec_validator import validate
from filinglens.app import create_app
from conftest import sign_in
from test_claims import ask


def test_generated_contract_has_discriminated_terminal_outcomes_and_valid_document(
    desk,
):
    client, credentials = desk
    document = client.get("/openapi.json").json()
    assert document["openapi"] == "3.1.2"
    validate(document)
    schema = document["paths"]["/api/v1/queries"]["post"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]
    assert schema["discriminator"]["propertyName"] == "status"
    assert len(schema["oneOf"]) == 5
    sign_in(client, credentials)
    result = ask(client, sources=["8-K"]).json()
    assert result["status"] == "answered" and result["gaps"] == []
