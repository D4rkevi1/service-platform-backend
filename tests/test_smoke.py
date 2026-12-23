def test_get_user_not_found(client, admin_headers):
    response = client.get("/api/v1/users/99999", headers=admin_headers)

    assert response.status_code == 404
