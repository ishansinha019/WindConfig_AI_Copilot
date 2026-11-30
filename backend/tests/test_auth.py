from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import NORTH_RIDGE_CONTRACT_ID, seed_database


def _login(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/v1/auth/token", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_login_and_me_roundtrip(unauthenticated_client: TestClient) -> None:
    res = unauthenticated_client.post(
        "/api/v1/auth/token",
        json={"email": "configurator@windconfig.demo", "password": "conf123"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["role"] == "configurator"
    assert body["name"] == "Casey Configurator"
    assert body["token_type"] == "bearer"

    me = unauthenticated_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json() == {
        "email": "configurator@windconfig.demo",
        "name": "Casey Configurator",
        "role": "configurator",
    }


def test_login_invalid_credentials_returns_401(unauthenticated_client: TestClient) -> None:
    res = unauthenticated_client.post(
        "/api/v1/auth/token",
        json={"email": "viewer@windconfig.demo", "password": "wrong"},
    )
    assert res.status_code == 401


def test_unauthenticated_requests_return_401(unauthenticated_client: TestClient) -> None:
    assert unauthenticated_client.get("/api/v1/auth/me").status_code == 401
    assert unauthenticated_client.get("/api/v1/contracts").status_code == 401
    assert (
        unauthenticated_client.post(
            "/api/v1/ai/chat", json={"question": "What is TBA?"}
        ).status_code
        == 401
    )


def test_role_hierarchy_on_av_configs(
    unauthenticated_client: TestClient, db_session: Session
) -> None:
    seed_database(db_session)

    viewer_token = _login(unauthenticated_client, "viewer@windconfig.demo", "view123")
    conf_token = _login(unauthenticated_client, "configurator@windconfig.demo", "conf123")
    pub_token = _login(unauthenticated_client, "publisher@windconfig.demo", "pub123")
    admin_token = _login(unauthenticated_client, "admin@windconfig.demo", "admin123")

    viewer_h = {"Authorization": f"Bearer {viewer_token}"}
    conf_h = {"Authorization": f"Bearer {conf_token}"}
    pub_h = {"Authorization": f"Bearer {pub_token}"}
    admin_h = {"Authorization": f"Bearer {admin_token}"}

    # Viewer can read contracts & configs, but cannot create
    assert unauthenticated_client.get("/api/v1/contracts", headers=viewer_h).status_code == 200
    assert (
        unauthenticated_client.post(
            f"/api/v1/contracts/{NORTH_RIDGE_CONTRACT_ID}/availability-configurations",
            headers=viewer_h,
            json={"snapshot_data": {"schema_version": 2, "basic_details": {"name": "Blocked"}}},
        ).status_code
        == 403
    )

    # Configurator can create a draft config, but cannot publish, clone, or delete
    create_res = unauthenticated_client.post(
        f"/api/v1/contracts/{NORTH_RIDGE_CONTRACT_ID}/availability-configurations",
        headers=conf_h,
        json={"snapshot_data": {"schema_version": 2, "basic_details": {"name": "Role Test"}}},
    )
    assert create_res.status_code == 201
    cfg = create_res.json()
    assert cfg["created_by"] == "Casey Configurator"
    acid = cfg["id"]
    vid = cfg["latest_version"]["id"]

    assert (
        unauthenticated_client.post(
            f"/api/v1/contracts/{NORTH_RIDGE_CONTRACT_ID}/availability-configurations/{acid}/versions/{vid}/publish",
            headers=conf_h,
        ).status_code
        == 403
    )
    assert (
        unauthenticated_client.post(
            f"/api/v1/contracts/{NORTH_RIDGE_CONTRACT_ID}/availability-configurations/{acid}/clone",
            headers=conf_h,
        ).status_code
        == 403
    )
    assert (
        unauthenticated_client.delete(
            f"/api/v1/contracts/{NORTH_RIDGE_CONTRACT_ID}/availability-configurations/{acid}",
            headers=conf_h,
        ).status_code
        == 403
    )

    # Publisher cannot clone or delete
    assert (
        unauthenticated_client.post(
            f"/api/v1/contracts/{NORTH_RIDGE_CONTRACT_ID}/availability-configurations/{acid}/clone",
            headers=pub_h,
        ).status_code
        == 403
    )
    assert (
        unauthenticated_client.delete(
            f"/api/v1/contracts/{NORTH_RIDGE_CONTRACT_ID}/availability-configurations/{acid}",
            headers=pub_h,
        ).status_code
        == 403
    )

    # Admin can clone and delete
    clone_res = unauthenticated_client.post(
        f"/api/v1/contracts/{NORTH_RIDGE_CONTRACT_ID}/availability-configurations/{acid}/clone",
        headers=admin_h,
    )
    assert clone_res.status_code == 201
    assert clone_res.json()["created_by"] == "Alex Admin"

    del_res = unauthenticated_client.delete(
        f"/api/v1/contracts/{NORTH_RIDGE_CONTRACT_ID}/availability-configurations/{acid}",
        headers=admin_h,
    )
    assert del_res.status_code == 204
