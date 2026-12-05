"""access_token : filiation des jetons (parent_token_id)

Additive et rétrocompatible : UNE colonne NULLABLE, sans clé étrangère, sans réécriture ni suppression. Les jetons existants gardent
`parent_token_id` NULL = « filiation inconnue » : ils se comportent EXACTEMENT comme avant (aucune révocation en cascade possible sur
eux). Les nouveaux jetons créés par un autre jeton portent l'identifiant de leur parent ; la vivacité d'un jeton est alors celle de
toute sa chaîne d'ascendants (révoqué, expiré ou introuvable ⇒ mort).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-04 15:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('access_token', schema=None) as b:
        b.add_column(sa.Column('parent_token_id', sa.String(length=26), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('access_token', schema=None) as b:
        b.drop_column('parent_token_id')
