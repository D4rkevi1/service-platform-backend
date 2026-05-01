def test_create_and_list_memory_person(client, auth_headers):
    response = client.post(
        "/api/v1/memory/people",
        json={
            "name": "Aaron Samuel",
            "relationship": "hijo",
            "description": "Nino reconocido por el usuario.",
            "notes": "Recordado por confirmacion verbal del usuario.",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Aaron Samuel"
    assert body["relationship"] == "hijo"
    assert body["confirmed_by_user"] is True

    list_response = client.get("/api/v1/memory/people", headers=auth_headers)

    assert list_response.status_code == 200
    people = list_response.json()
    assert any(person["name"] == "Aaron Samuel" for person in people)


def test_create_and_list_memory_place(client, auth_headers):
    response = client.post(
        "/api/v1/memory/places",
        json={
            "name": "Mi cocina",
            "place_type": "room",
            "description": "Cocina de la casa del usuario.",
            "address_label": "Casa principal",
            "city": "Bogota",
            "latitude": "4.7110",
            "longitude": "-74.0721",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Mi cocina"
    assert body["city"] == "Bogota"
    assert body["confirmed_by_user"] is True

    list_response = client.get("/api/v1/memory/places", headers=auth_headers)

    assert list_response.status_code == 200
    places = list_response.json()
    assert any(place["name"] == "Mi cocina" for place in places)


def test_memory_requires_authentication(client):
    response = client.get("/api/v1/memory/people")

    assert response.status_code == 401
