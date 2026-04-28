def test_get_user_not_found(client, auth_headers):
    response = client.get("/api/v1/users/99999", headers=auth_headers)

    assert response.status_code == 404
