from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permission, user_has_permission
from app.database import get_db
from app.models.permission import Permission
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.user import User


router = APIRouter(prefix="/roles", tags=["Roles and Permissions"])


@router.get("")
def list_roles_and_permissions(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("users:manage")),
):
    is_platform_admin = user_has_permission(
        db, current_user.id, "platform:manage"
    )
    statement = (
        select(
            Role.name,
            Role.scope,
            Role.description,
            Permission.permission_key,
            Permission.description,
        )
        .outerjoin(RolePermission, RolePermission.role_id == Role.id)
        .outerjoin(Permission, Permission.id == RolePermission.permission_id)
        .order_by(Role.scope, Role.name, Permission.permission_key)
    )
    if not is_platform_admin:
        statement = statement.where(Role.scope == "hospital")

    rows = db.execute(statement).all()
    roles_by_name: dict[str, dict] = {}
    for name, scope, description, permission_key, permission_description in rows:
        role = roles_by_name.setdefault(
            name,
            {
                "name": name,
                "scope": scope,
                "description": description,
                "permissions": [],
            },
        )
        if permission_key:
            role["permissions"].append(
                {"key": permission_key, "description": permission_description}
            )

    return {"items": list(roles_by_name.values())}
