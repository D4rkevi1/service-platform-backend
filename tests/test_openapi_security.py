from app.main import app


def test_openapi_has_bearer_security():
    app.openapi_schema = None
    schema = app.openapi()
    security_schemes = schema["components"]["securitySchemes"]

    assert security_schemes["BearerAuth"]["scheme"] == "bearer"
    assert "security" not in schema["paths"]["/health"]["get"]
    assert schema["paths"]["/api/v1/users/"]["get"]["security"] == [
        {"BearerAuth": []}
    ]
    assert "security" not in schema["paths"]["/api/v1/auth/login"]["post"]
