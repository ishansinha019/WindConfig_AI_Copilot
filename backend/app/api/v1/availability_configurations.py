from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.auth import TokenPayload, UserRole, get_current_user, require_role
from app.db.session import get_db
from app.schemas.availability_configuration import (
    AvailabilityConfigDetail,
    AvailabilityConfigListResponse,
    AvConfigVersionResponse,
    AvDiffResponse,
    AvValidationReadinessResponse,
    CreateAvailabilityConfigRequest,
    SaveAvDraftRequest,
)
from app.services.availability_configurations import (
    _load_av_config,
    _load_contract_with_assets,
    clone_availability_configuration,
    compute_av_diff,
    create_availability_configuration,
    delete_availability_configuration,
    get_availability_configuration,
    get_av_version,
    list_availability_configurations,
    list_av_versions,
    publish_av_version,
    save_av_draft,
    validate_av_readiness,
)

router = APIRouter(
    prefix="/contracts/{contract_id}/availability-configurations",
    tags=["availability-configurations"],
)

# Shorthand dependency alias
CurrentUser = Annotated[TokenPayload, Depends(get_current_user)]


@router.get("", response_model=AvailabilityConfigListResponse)
def list_av_configs_endpoint(
    contract_id: UUID,
    _user: CurrentUser,
    db: Session = Depends(get_db),
) -> AvailabilityConfigListResponse:
    items = list_availability_configurations(db=db, contract_id=contract_id)
    return AvailabilityConfigListResponse(availability_configurations=items)


@router.post(
    "",
    response_model=AvailabilityConfigDetail,
    status_code=status.HTTP_201_CREATED,
)
def create_av_config_endpoint(
    contract_id: UUID,
    payload: CreateAvailabilityConfigRequest,
    user: Annotated[TokenPayload, Depends(require_role(UserRole.configurator))],
    db: Session = Depends(get_db),
) -> AvailabilityConfigDetail:
    return create_availability_configuration(
        db=db,
        contract_id=contract_id,
        snapshot=payload.snapshot_data,
        actor=user.name,
    )


@router.get("/{acid}", response_model=AvailabilityConfigDetail)
def get_av_config_endpoint(
    contract_id: UUID,
    acid: UUID,
    _user: CurrentUser,
    db: Session = Depends(get_db),
) -> AvailabilityConfigDetail:
    return get_availability_configuration(db=db, contract_id=contract_id, acid=acid)


@router.post(
    "/{acid}/drafts",
    response_model=AvConfigVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def save_av_draft_endpoint(
    contract_id: UUID,
    acid: UUID,
    payload: SaveAvDraftRequest,
    user: Annotated[TokenPayload, Depends(require_role(UserRole.configurator))],
    db: Session = Depends(get_db),
) -> AvConfigVersionResponse:
    version = save_av_draft(
        db=db,
        contract_id=contract_id,
        acid=acid,
        base_version=payload.base_version,
        snapshot=payload.snapshot_data,
        actor=user.name,
    )
    return AvConfigVersionResponse.model_validate(version)


@router.get("/{acid}/versions", response_model=list[AvConfigVersionResponse])
def list_av_versions_endpoint(
    contract_id: UUID,
    acid: UUID,
    _user: CurrentUser,
    db: Session = Depends(get_db),
) -> list[AvConfigVersionResponse]:
    versions = list_av_versions(db=db, contract_id=contract_id, acid=acid)
    return [AvConfigVersionResponse.model_validate(v) for v in versions]


@router.get("/{acid}/versions/{vid}", response_model=AvConfigVersionResponse)
def get_av_version_endpoint(
    contract_id: UUID,
    acid: UUID,
    vid: UUID,
    _user: CurrentUser,
    db: Session = Depends(get_db),
) -> AvConfigVersionResponse:
    version = get_av_version(db=db, contract_id=contract_id, acid=acid, vid=vid)
    return AvConfigVersionResponse.model_validate(version)


@router.get("/{acid}/versions/{vid}/readiness", response_model=AvValidationReadinessResponse)
def get_av_readiness_endpoint(
    contract_id: UUID,
    acid: UUID,
    vid: UUID,
    _user: CurrentUser,
    db: Session = Depends(get_db),
) -> AvValidationReadinessResponse:
    contract = _load_contract_with_assets(db, contract_id)
    av_config = _load_av_config(db, contract_id, acid)
    version = get_av_version(db, contract_id, acid, vid)
    return validate_av_readiness(contract=contract, av_config=av_config, version=version)


@router.post("/{acid}/versions/{vid}/publish", response_model=AvConfigVersionResponse)
def publish_av_version_endpoint(
    contract_id: UUID,
    acid: UUID,
    vid: UUID,
    user: Annotated[TokenPayload, Depends(require_role(UserRole.publisher))],
    db: Session = Depends(get_db),
) -> AvConfigVersionResponse:
    version = publish_av_version(
        db=db,
        contract_id=contract_id,
        acid=acid,
        vid=vid,
        actor=user.name,
    )
    return AvConfigVersionResponse.model_validate(version)


@router.get("/{acid}/diff", response_model=AvDiffResponse)
def get_av_diff_endpoint(
    contract_id: UUID,
    acid: UUID,
    _user: CurrentUser,
    v_from: UUID = Query(...),
    v_to: UUID = Query(...),
    db: Session = Depends(get_db),
) -> AvDiffResponse:
    version_from = get_av_version(db=db, contract_id=contract_id, acid=acid, vid=v_from)
    version_to = get_av_version(db=db, contract_id=contract_id, acid=acid, vid=v_to)
    return compute_av_diff(version_from, version_to)


@router.delete("/{acid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_av_config_endpoint(
    contract_id: UUID,
    acid: UUID,
    _user: Annotated[TokenPayload, Depends(require_role(UserRole.admin))],
    db: Session = Depends(get_db),
) -> Response:
    delete_availability_configuration(db=db, contract_id=contract_id, acid=acid)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{acid}/clone",
    response_model=AvailabilityConfigDetail,
    status_code=status.HTTP_201_CREATED,
)
def clone_av_config_endpoint(
    contract_id: UUID,
    acid: UUID,
    user: Annotated[TokenPayload, Depends(require_role(UserRole.admin))],
    db: Session = Depends(get_db),
) -> AvailabilityConfigDetail:
    return clone_availability_configuration(
        db=db,
        contract_id=contract_id,
        acid=acid,
        actor=user.name,
    )
