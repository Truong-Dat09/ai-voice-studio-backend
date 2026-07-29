from __future__ import annotations

from fastapi import APIRouter

from app.core.response import ApiResponse, create_success_response
from app.dependencies.auth import CurrentAdmin, CurrentUser
from app.dependencies.model_manager import ApplicationModelManager
from app.model_manager import ModelArtifact, ModelInstallation, ModelManifest
from app.schemas.model_manager import (
    ModelActionResponse,
    ModelArtifactResponse,
    ModelInstallationResponse,
    ModelManifestRequest,
    ModelManifestResponse,
    ModelPruneResponse,
    ModelStorageResponse,
)

router = APIRouter(prefix="/model-manager", tags=["Model Manager"])


def _manifest_response(manifest: ModelManifest) -> ModelManifestResponse:
    return ModelManifestResponse(
        model_id=manifest.model_id,
        provider=manifest.provider,
        version=manifest.version,
        display_name=manifest.display_name,
        license_name=manifest.license_name,
        description=manifest.description,
        artifacts=[
            ModelArtifactResponse(
                filename=item.filename,
                source=item.source,
                sha256=item.sha256,
                size_bytes=item.size_bytes,
                archive_type=item.archive_type,
            )
            for item in manifest.artifacts
        ],
    )


def _installation_response(item: ModelInstallation) -> ModelInstallationResponse:
    return ModelInstallationResponse(
        model_id=item.model_id,
        version=item.version,
        state=item.state,
        path=str(item.path) if item.path is not None else None,
        active=item.active,
        installed_bytes=item.installed_bytes,
        message=item.message,
    )


@router.get("/catalog", response_model=ApiResponse[list[ModelManifestResponse]])
async def list_catalog(
    current_user: CurrentUser,
    manager: ApplicationModelManager,
) -> ApiResponse[list[ModelManifestResponse]]:
    del current_user
    return create_success_response([_manifest_response(item) for item in manager.catalog.list()])


@router.post("/catalog", response_model=ApiResponse[ModelManifestResponse])
async def register_manifest(
    payload: ModelManifestRequest,
    current_admin: CurrentAdmin,
    manager: ApplicationModelManager,
) -> ApiResponse[ModelManifestResponse]:
    del current_admin
    manifest = ModelManifest(
        model_id=payload.model_id,
        provider=payload.provider,
        version=payload.version,
        display_name=payload.display_name,
        license_name=payload.license_name,
        description=payload.description,
        artifacts=tuple(
            ModelArtifact(
                filename=item.filename,
                source=item.source,
                sha256=item.sha256.lower(),
                size_bytes=item.size_bytes,
                archive_type=item.archive_type,
            )
            for item in payload.artifacts
        ),
    )
    manager.catalog.register(manifest, replace=payload.replace)
    return create_success_response(_manifest_response(manifest))


@router.get("/installations", response_model=ApiResponse[list[ModelInstallationResponse]])
async def list_installations(
    current_user: CurrentUser,
    manager: ApplicationModelManager,
    model_id: str | None = None,
) -> ApiResponse[list[ModelInstallationResponse]]:
    del current_user
    items = manager.list_installations(model_id=model_id)
    return create_success_response([_installation_response(item) for item in items])


@router.post(
    "/models/{model_id}/versions/{version}/install",
    response_model=ApiResponse[ModelActionResponse],
)
async def install_model(
    model_id: str,
    version: str,
    current_admin: CurrentAdmin,
    manager: ApplicationModelManager,
    activate: bool = True,
) -> ApiResponse[ModelActionResponse]:
    del current_admin
    item = await manager.install(model_id, version, activate=activate)
    return create_success_response(
        ModelActionResponse(
            model_id=item.model_id,
            version=item.version,
            state=item.state,
            active=item.active,
        )
    )


@router.post(
    "/models/{model_id}/versions/{version}/activate",
    response_model=ApiResponse[ModelActionResponse],
)
async def activate_model(
    model_id: str,
    version: str,
    current_admin: CurrentAdmin,
    manager: ApplicationModelManager,
) -> ApiResponse[ModelActionResponse]:
    del current_admin
    manager.activate(model_id, version)
    item = manager.status(model_id, version)
    return create_success_response(
        ModelActionResponse(
            model_id=item.model_id,
            version=item.version,
            state=item.state,
            active=item.active,
        )
    )


@router.post(
    "/models/{model_id}/rollback",
    response_model=ApiResponse[ModelActionResponse],
)
async def rollback_model(
    model_id: str,
    current_admin: CurrentAdmin,
    manager: ApplicationModelManager,
) -> ApiResponse[ModelActionResponse]:
    del current_admin
    item = manager.rollback(model_id)
    return create_success_response(
        ModelActionResponse(
            model_id=item.model_id,
            version=item.version,
            state=item.state,
            active=item.active,
        )
    )


@router.delete("/models/{model_id}/versions/{version}", response_model=ApiResponse[bool])
async def uninstall_model(
    model_id: str,
    version: str,
    current_admin: CurrentAdmin,
    manager: ApplicationModelManager,
) -> ApiResponse[bool]:
    del current_admin
    manager.uninstall(model_id, version)
    return create_success_response(True)


@router.get("/storage", response_model=ApiResponse[ModelStorageResponse])
async def model_storage(
    current_user: CurrentUser,
    manager: ApplicationModelManager,
) -> ApiResponse[ModelStorageResponse]:
    del current_user
    return create_success_response(ModelStorageResponse(**manager.storage_usage()))


@router.delete("/downloads", response_model=ApiResponse[ModelPruneResponse])
async def prune_downloads(
    current_admin: CurrentAdmin,
    manager: ApplicationModelManager,
) -> ApiResponse[ModelPruneResponse]:
    del current_admin
    return create_success_response(ModelPruneResponse(removed_bytes=manager.prune_downloads()))
