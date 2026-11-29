from tests.conftest import auth_headers, register


def create(client, headers, **body):
    response = client.post(
        "/items", json={"content": "The capital of Australia is Canberra", **body}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_create_preserves_raw_and_trims_content(client, user_headers):
    item = create(client, user_headers, content="  Canberra  \n", prompt="  ", source="Quiz")
    assert item["original_content_raw"] == "  Canberra  \n"
    assert item["content"] == "Canberra"
    assert item["prompt"] is None  # blank optional fields become null
    assert item["source"] == "Quiz"
    assert item["status"] == "learning"


def test_blank_content_rejected(client, user_headers):
    response = client.post("/items", json={"content": "   "}, headers=user_headers)
    assert response.status_code == 422


def test_edit_never_changes_original(client, user_headers):
    item = create(client, user_headers)
    response = client.patch(
        f"/items/{item['id']}",
        json={
            "content": "Canberra is Australia's capital",
            "prompt": "Capital of Australia?",
            "original_content_raw": "hacked",
        },
        headers=user_headers,
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["content"] == "Canberra is Australia's capital"
    assert updated["prompt"] == "Capital of Australia?"
    assert updated["original_content_raw"] == "The capital of Australia is Canberra"


def test_patch_can_clear_prompt_but_not_content(client, user_headers):
    item = create(client, user_headers, prompt="Capital of Australia?")
    cleared = client.patch(f"/items/{item['id']}", json={"prompt": None}, headers=user_headers)
    assert cleared.json()["prompt"] is None
    bad = client.patch(f"/items/{item['id']}", json={"content": None}, headers=user_headers)
    assert bad.status_code == 422


def test_list_get_delete(client, user_headers):
    first = create(client, user_headers, content="one")
    second = create(client, user_headers, content="two")
    listed = client.get("/items", headers=user_headers).json()
    assert [i["content"] for i in listed] == ["two", "one"]

    assert client.delete(f"/items/{first['id']}", headers=user_headers).status_code == 204
    assert client.get(f"/items/{first['id']}", headers=user_headers).status_code == 404
    assert [i["id"] for i in client.get("/items", headers=user_headers).json()] == [second["id"]]


def test_users_cannot_touch_each_others_items(client, user_headers):
    item = create(client, user_headers)
    other = auth_headers(register(client, "b@example.com")["token"])
    path = f"/items/{item['id']}"
    assert client.get(path, headers=other).status_code == 404
    assert client.patch(path, json={"content": "x"}, headers=other).status_code == 404
    assert client.delete(path, headers=other).status_code == 404
    assert client.post(f"{path}/review", json={"rating": 3}, headers=other).status_code == 404
    assert client.get("/items", headers=other).json() == []
    assert client.get("/reviews/queue", headers=other).json()["entries"] == []
    # The owner still has it, untouched.
    assert client.get(path, headers=user_headers).json()["content"] == item["content"]
