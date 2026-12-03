"""negative_search : version du moteur de recherche négative et mesures brutes (D2)

Additive (aucune suppression, aucune réécriture) : colonnes NULLABLES. Les lignes existantes gardent `neg_version` NULL, ce qui les
désigne comme produites par le moteur historique (seuils jamais calibrés) : elles ne sont JAMAIS réinterprétées.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-03 10:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('negative_search', schema=None) as b:
        b.add_column(sa.Column('neg_version', sa.String(length=16), nullable=True))
        b.add_column(sa.Column('measures', sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('negative_search', schema=None) as b:
        b.drop_column('measures')
        b.drop_column('neg_version')
