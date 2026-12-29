"""Restore original WhatsApp history and phone numbers."""

from alembic import op
import sqlalchemy as sa

from app.core.security import cipher, keyed

revision = "af3b4ea1bd72"
down_revision = "6582fa9d09b4"


def upgrade():
    db = op.get_bind()
    op.add_column("inbox", sa.Column("media_type", sa.String()))
    op.add_column("conversation", sa.Column("phone", sa.String()))
    for cid, encrypted, digest in db.execute(
        sa.text("SELECT id, phone_cipher, phone_key FROM conversation")
    ):
        number = cipher.decrypt(encrypted).decode()
        if keyed(number) != digest:
            raise RuntimeError("Kunci nomor tidak cocok. Migrasi dibatalkan.")
        db.execute(
            sa.text("UPDATE conversation SET phone=:number WHERE id=:cid"),
            dict(number=number, cid=cid),
        )
    op.alter_column("conversation", "phone", nullable=False)
    op.create_unique_constraint("conversation_phone_key", "conversation", ["phone"])
    op.drop_column("conversation", "phone_key")
    op.drop_column("conversation", "phone_cipher")
    op.alter_column("message", "safe_text", new_column_name="text")
    rows = db.execute(
        sa.text("""
        SELECT m.id, CASE m.direction WHEN 'in' THEN i.payload_cipher WHEN 'out' THEN d.payload_cipher END
        FROM message m
        LEFT JOIN inbox i USING (conversation_id,event_key)
        LEFT JOIN delivery d USING (conversation_id,event_key)
    """)
    )
    for mid, payload in rows:
        if payload is None:
            raise RuntimeError("Sumber pesan tidak ditemukan. Migrasi dibatalkan.")
        db.execute(
            sa.text("UPDATE message SET text=:body WHERE id=:mid"),
            dict(mid=mid, body=cipher.decrypt(payload).decode()),
        )
    for cid, key, at, payload in db.execute(
        sa.text("""
        SELECT i.conversation_id,i.event_key,i.created_at,i.payload_cipher FROM inbox i
        WHERE NOT EXISTS (SELECT 1 FROM message m WHERE m.event_key=i.event_key)
    """)
    ):
        db.execute(
            sa.text("""INSERT INTO message(conversation_id,event_key,created_at,direction,text)
            VALUES (:cid,:key,:at,'in',:body)"""),
            dict(cid=cid, key=key, at=at, body=cipher.decrypt(payload).decode()),
        )


def downgrade():
    db = op.get_bind()
    op.add_column("conversation", sa.Column("phone_cipher", sa.LargeBinary()))
    op.add_column("conversation", sa.Column("phone_key", sa.LargeBinary()))
    for cid, number in db.execute(sa.text("SELECT id,phone FROM conversation")):
        db.execute(
            sa.text(
                "UPDATE conversation SET phone_cipher=:encrypted,phone_key=:digest WHERE id=:cid"
            ),
            dict(
                cid=cid, encrypted=cipher.encrypt(number.encode()), digest=keyed(number)
            ),
        )
    for col in ("phone_key", "phone_cipher"):
        op.alter_column("conversation", col, nullable=False)
    op.create_unique_constraint(
        "conversation_phone_key_key", "conversation", ["phone_key"]
    )
    op.drop_column("inbox", "media_type")
    op.drop_column("conversation", "phone")
    op.alter_column("message", "text", new_column_name="safe_text")
    db.execute(
        sa.text(
            "DELETE FROM message WHERE direction='in' AND event_key IN (SELECT event_key FROM inbox WHERE state!='done')"
        )
    )
    db.execute(sa.text("UPDATE message SET safe_text='[Pesan disamarkan]'"))
