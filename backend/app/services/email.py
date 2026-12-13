"""Envoi d'emails transactionnels (log / SMTP / Resend / Ayeba Mail)."""

from __future__ import annotations

import logging
import re
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from uuid import uuid4

import httpx

from app.settings import settings

logger = logging.getLogger(__name__)


class EmailTransientError(Exception):
    """Erreur transitoire du provider mail (429 rate-limit, 5xx panne).

    Levée pour que la tâche Celery retente avec un délai au lieu de perdre
    le mail. Les 4xx métier (400/401/422) restent des échecs définitifs.
    """

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _sender_domain() -> str:
    """Domaine d'envoi extrait de EMAIL_FROM (ex. sombatekaonline.com)."""
    return settings.email_from.split("@")[-1].rstrip(">").strip()


def _sender_for(email_type: str) -> str:
    """Adresse From par type d'email — archi identique aux grandes marketplaces
    (securite@ pour les codes, commandes@ pour les commandes, etc.)."""
    d = _sender_domain()
    return {
        "otp": f"SombaTeka Sécurité <securite@{d}>",
        "verify": f"SombaTeka Sécurité <securite@{d}>",
        "reset": f"SombaTeka Sécurité <securite@{d}>",
        "receipt": f"SombaTeka Facturation <facturation@{d}>",
        "billing": f"SombaTeka Facturation <facturation@{d}>",
        "order": f"SombaTeka Commandes <commandes@{d}>",
        "message": f"SombaTeka <messagerie@{d}>",
        "pro": f"SombaTeka Vendeurs <vendeurs@{d}>",
        "moderation": f"SombaTeka Modération <moderation@{d}>",
        "welcome": f"SombaTeka <hello@{d}>",
        "digest": f"SombaTeka <news@{d}>",
        "support": f"SombaTeka Support <support@{d}>",
        "alert": f"SombaTeka Alertes <alertes@{d}>",
    }.get(email_type, settings.email_from)


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValueError("Adresse email invalide")
    return email


# ---------------------------------------------------------------------------
# Design system email — composants premium (carte centrée, tables compatibles
# Outlook, styles inline). Utilisés par le wrapper + les corps transactionnels.
# ---------------------------------------------------------------------------

_BRAND = "#2563eb"
_INK = "#0f172a"        # titres
_BODY = "#334155"       # texte courant
_MUTED = "#64748b"      # texte secondaire
_FAINT = "#94a3b8"      # footer
_BG = "#f1f5f9"         # fond page
_LINE = "#e2e8f0"       # bordures


def email_h1(text: str) -> str:
    return (
        f'<h1 style="margin:0 0 18px;font-size:21px;line-height:1.3;'
        f'font-weight:700;color:{_INK};letter-spacing:-0.2px">{text}</h1>'
    )


def email_p(html: str, *, muted: bool = False) -> str:
    color = _MUTED if muted else _BODY
    return (
        f'<p style="margin:0 0 16px;font-size:15px;line-height:1.65;'
        f'color:{color}">{html}</p>'
    )


def email_list(items: list[str]) -> str:
    lis = "".join(
        f'<li style="margin:0 0 6px">{i}</li>' for i in items
    )
    return (
        f'<ul style="margin:0 0 18px;padding-left:20px;font-size:15px;'
        f'line-height:1.65;color:{_BODY}">{lis}</ul>'
    )


def email_cta(url: str, label: str, *, center: bool = True) -> str:
    align = "center" if center else "left"
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'style="margin:26px 0 10px"><tr><td align="{align}">'
        f'<a href="{url}" style="display:inline-block;background:{_BRAND};'
        'color:#ffffff;font-size:15px;font-weight:600;text-decoration:none;'
        'padding:13px 34px;border-radius:10px;letter-spacing:0.2px">'
        f'{label}</a></td></tr></table>'
    )


def email_kv(rows: list[tuple[str, str]]) -> str:
    """Tableau de détails (commande, reçu…) — libellé gris / valeur en gras."""
    cells = "".join(
        '<tr>'
        f'<td style="padding:11px 16px;font-size:14px;color:{_MUTED};'
        f'border-bottom:1px solid {_LINE}">{label}</td>'
        f'<td style="padding:11px 16px;font-size:14px;color:{_INK};'
        f'font-weight:600;text-align:right;border-bottom:1px solid {_LINE}">'
        f'{value}</td></tr>'
        for label, value in rows
    )
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'style="margin:6px 0 22px;background:#f8fafc;border:1px solid {_LINE};'
        f'border-radius:10px">{cells}</table>'
    )


_CALLOUT_KINDS = {
    "info":    ("#eff6ff", "#2563eb"),
    "success": ("#f0fdf4", "#16a34a"),
    "warning": ("#fffbeb", "#d97706"),
    "danger":  ("#fef2f2", "#dc2626"),
}


def email_callout(html: str, *, kind: str = "info") -> str:
    """Encadré coloré — info (bleu), success (vert), warning (ambre), danger (rouge)."""
    bg, border = _CALLOUT_KINDS.get(kind, _CALLOUT_KINDS["info"])
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'style="margin:18px 0 22px"><tr><td style="background:{bg};'
        f'border-left:4px solid {border};border-radius:8px;padding:14px 16px;'
        f'font-size:14px;line-height:1.55;color:#1e293b">{html}</td></tr></table>'
    )


def email_badge(text: str, *, kind: str = "info") -> str:
    """Pastille de statut (ex. « Paiement confirmé »)."""
    bg, fg = _CALLOUT_KINDS.get(kind, _CALLOUT_KINDS["info"])
    return (
        f'<span style="display:inline-block;background:{bg};color:{fg};'
        'font-size:12px;font-weight:700;letter-spacing:0.4px;text-transform:uppercase;'
        f'padding:5px 12px;border-radius:999px;margin:0 0 14px">{text}</span>'
    )


def email_code(code: str) -> str:
    """Boîte du code de vérification — grand, centré, monospace."""
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        'style="margin:8px 0 4px"><tr><td align="center" style="padding:6px 0">'
        f'<div style="display:inline-block;background:#f8fafc;border:1px solid {_LINE};'
        'border-radius:12px;padding:16px 36px;font-size:30px;font-weight:800;'
        f'letter-spacing:9px;color:{_INK};font-family:Consolas,Monaco,'
        f'Courier New,monospace">{code}</div></td></tr></table>'
    )


_STATUS_ICONS = {
    "success": ("#f0fdf4", "#16a34a", "&#10003;"),   # ✓
    "info":    ("#eff6ff", "#2563eb", "i"),
    "warning": ("#fffbeb", "#d97706", "!"),
    "danger":  ("#fef2f2", "#dc2626", "&#10007;"),   # ✕
}


def email_status_icon(kind: str = "info") -> str:
    """Grand cercle de statut centré en tête de carte (façon Stripe/Apple)."""
    bg, fg, symbol = _STATUS_ICONS.get(kind, _STATUS_ICONS["info"])
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0">'
        '<tr><td align="center" style="padding:0 0 20px">'
        f'<div style="width:56px;height:56px;border-radius:28px;background:{bg};'
        f'color:{fg};font-size:26px;font-weight:700;line-height:56px;'
        f'text-align:center;font-family:Arial,sans-serif">{symbol}</div>'
        '</td></tr></table>'
    )


def email_steps(steps: list[str], current: int) -> str:
    """Suivi de commande façon Amazon : étapes numérotées reliées par des traits.

    `current` = index de l'étape en cours (0-based). Les étapes passées sont
    cochées en vert, l'étape courante en bleu, les suivantes en gris.
    """
    cells = []
    for i, label in enumerate(steps):
        if i < current:
            dot_bg, dot_fg, mark = "#16a34a", "#ffffff", "&#10003;"
        elif i == current:
            dot_bg, dot_fg, mark = _BRAND, "#ffffff", str(i + 1)
        else:
            dot_bg, dot_fg, mark = "#e2e8f0", _MUTED, str(i + 1)
        label_color = _INK if i <= current else _FAINT
        label_weight = "600" if i == current else "500"
        cells.append(
            f'<td align="center" style="vertical-align:top;width:{int(100 / len(steps))}%">'
            f'<div style="width:28px;height:28px;border-radius:14px;background:{dot_bg};'
            f'color:{dot_fg};font-size:13px;font-weight:700;line-height:28px;'
            f'text-align:center;margin:0 auto">{mark}</div>'
            f'<div style="font-size:11px;line-height:1.35;color:{label_color};'
            f'font-weight:{label_weight};padding-top:6px">{label}</div></td>'
        )
        if i < len(steps) - 1:
            line_color = "#16a34a" if i < current else _LINE
            cells.append(
                '<td style="vertical-align:top;padding-top:13px" width="8%">'
                f'<div style="border-top:2px solid {line_color}"></div></td>'
            )
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'style="margin:20px 0 26px"><tr>{"".join(cells)}</tr></table>'
    )


def email_divider() -> str:
    return f'<div style="border-top:1px solid {_LINE};margin:26px 0"></div>'


def email_signature() -> str:
    return (
        f'<p style="margin:22px 0 0;font-size:15px;line-height:1.6;color:{_BODY}">'
        'À très vite,<br><strong>L’équipe SombaTeka</strong></p>'
    )


def _html_wrapper(title: str, body_html: str, *, preheader: str | None = None) -> str:
    """Gabarit premium — fond gris clair, carte blanche centrée 600 px,
    footer légal complet (identité entreprise + liens, façon Stripe/Vercel)."""
    base = settings.public_base_url.rstrip("/")
    logo_url = f"{base}/icons/Icon-192.png"
    preview = (preheader or title).replace('"', "&quot;")[:150]
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="x-apple-disable-message-reformatting">
<title>{title}</title>
<!--[if mso]><style>table,td{{font-family:Segoe UI,Arial,sans-serif !important}}</style><![endif]-->
</head>
<body style="margin:0;padding:0;background-color:{_BG};
font-family:'Segoe UI',-apple-system,BlinkMacSystemFont,Roboto,Arial,sans-serif">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all">{preview}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"
       style="background-color:{_BG}">
  <tr><td align="center" style="padding:34px 14px 44px">
    <table role="presentation" width="600" cellpadding="0" cellspacing="0"
           style="width:100%;max-width:600px">

      <tr><td align="center" style="padding-bottom:22px">
        <table role="presentation" cellpadding="0" cellspacing="0"><tr>
          <td style="vertical-align:middle">
            <img src="{logo_url}" width="36" height="36" alt="SombaTeka"
                 style="display:block;border-radius:9px" />
          </td>
          <td style="vertical-align:middle;padding-left:10px">
            <span style="font-size:20px;font-weight:700;color:{_INK};
                  letter-spacing:-0.3px">SombaTeka</span>
          </td>
        </tr></table>
      </td></tr>

      <tr><td>
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0"
               style="background:#ffffff;border:1px solid {_LINE};
                      border-radius:16px">
          <tr><td style="padding:36px 34px 30px">
            {body_html}
          </td></tr>
        </table>
      </td></tr>

      <tr><td align="center" style="padding:26px 10px 0">
        <p style="margin:0 0 8px;font-size:12px;line-height:1.6;color:{_FAINT}">
          <strong style="color:{_MUTED}">SombaTeka</strong> — la marketplace
          de confiance en République Démocratique du Congo
        </p>
        <p style="margin:0 0 10px;font-size:12px;line-height:1.6;color:{_FAINT}">
          ETS DEVALPHA1 · 3, av. Mbubu, Q/Kinkole Pêcheur, C/Nsele, Kinshasa, RDC
        </p>
        <p style="margin:0 0 12px;font-size:12px">
          <a href="{base}" style="color:{_MUTED};text-decoration:underline">sombatekaonline.com</a>
          &nbsp;·&nbsp;
          <a href="mailto:support@sombatekaonline.com" style="color:{_MUTED};text-decoration:underline">Support</a>
          &nbsp;·&nbsp;
          <a href="{base}/privacy" style="color:{_MUTED};text-decoration:underline">Confidentialité</a>
          &nbsp;·&nbsp;
          <a href="{base}/terms" style="color:{_MUTED};text-decoration:underline">CGU</a>
        </p>
        <p style="margin:0;font-size:11px;line-height:1.6;color:{_FAINT}">
          Cet e-mail a été envoyé automatiquement — vous le recevez parce que vous
          avez un compte ou une activité sur SombaTeka.
        </p>
      </td></tr>

    </table>
  </td></tr>
</table>
</body>
</html>"""


def send_email(
    to: str,
    subject: str,
    text_body: str,
    *,
    html_body: str | None = None,
    email_type: str = "notification",
    template_data: dict | None = None,
    idempotency_key: str | None = None,
    reply_to: str | None = None,
) -> bool:
    """Envoie un email. Retourne True si l'envoi a réussi (ou simulé en dev).

    `email_type` détermine l'expéditeur From (securite@, commandes@, ...).
    `reply_to` : adresse recevant les réponses (support@ par défaut).
    `template_data` / `idempotency_key` ne sont utilisés que par Ayeba Mail.
    """
    try:
        recipient = normalize_email(to)
    except ValueError:
        logger.warning("Invalid email address: %s", to)
        return False

    provider = (settings.email_provider or "log").lower()
    html = html_body or _html_wrapper(
        subject, email_p(text_body.replace(chr(10), "<br>"))
    )

    if provider == "log":
        logger.info("EMAIL [%s] subject=%s\n%s", recipient, subject, text_body)
        return True

    from_addr = _sender_for(email_type)
    reply_to_addr = reply_to or settings.support_email

    def _dispatch(name: str) -> bool:
        if name == "smtp":
            return _send_smtp(recipient, subject, text_body, html, from_addr, reply_to_addr)
        if name == "resend":
            return _send_resend(recipient, subject, text_body, html, from_addr, reply_to_addr)
        if name == "ayeba":
            return _send_ayeba(
                recipient,
                subject,
                text_body,
                html,
                email_type=email_type,
                template_data=template_data,
                idempotency_key=idempotency_key,
                from_addr=from_addr,
                reply_to=reply_to_addr,
            )
        return False

    if provider in ("smtp", "resend", "ayeba"):
        if _dispatch(provider):
            return True
        # Provider principal indisponible → secours automatique configuré
        fallback = (settings.email_fallback_provider or "").lower()
        if fallback in ("smtp", "resend", "ayeba") and fallback != provider:
            logger.warning(
                "Email provider %s indisponible (%s → %s) — secours %s",
                provider, email_type, recipient, fallback,
            )
            return _dispatch(fallback)
        return False

    logger.warning("Unknown email provider %s — logging only", provider)
    logger.info("EMAIL [%s] subject=%s\n%s", recipient, subject, text_body)
    return True


def send_email_async(
    to: str,
    subject: str,
    text_body: str,
    *,
    html_body: str | None = None,
    email_type: str = "notification",
    template_data: dict | None = None,
    idempotency_key: str | None = None,
    reply_to: str | None = None,
) -> bool:
    """Version non bloquante : file Celery → réponse API instantanée, envoi en
    tâche de fond (le provider Ayeba met ~5-12 s à répondre).

    Retourne True si la tâche est enfilee (pas une garantie de livraison).
    En dev (`provider=log`), envoi synchrone pour voir les logs directement.
    """
    if (settings.email_provider or "log").lower() == "log":
        return send_email(
            to,
            subject,
            text_body,
            html_body=html_body,
            email_type=email_type,
            template_data=template_data,
            idempotency_key=idempotency_key,
            reply_to=reply_to,
        )
    try:
        from app.tasks.email import send_email_task

        send_email_task.apply_async(
            kwargs={
                "to": to,
                "subject": subject,
                "text_body": text_body,
                "html_body": html_body,
                "email_type": email_type,
                "template_data": template_data,
                "idempotency_key": idempotency_key,
                "reply_to": reply_to,
            }
        )
        return True
    except Exception:
        # Broker indisponible → envoi synchrone en dernier recours
        logger.exception("email queue indisponible (%s → %s) — envoi synchrone", email_type, to)
        try:
            return send_email(
                to,
                subject,
                text_body,
                html_body=html_body,
                email_type=email_type,
                template_data=template_data,
                idempotency_key=idempotency_key,
                reply_to=reply_to,
            )
        except EmailTransientError:
            logger.error("envoi synchrone : provider transitoirement indisponible (%s → %s)", email_type, to)
            return False


def send_otp_email(email: str, code: str, *, purpose: str = "login") -> bool:
    subjects = {
        "login": "SombaTeka — votre code de connexion",
        "register": "SombaTeka — confirmez votre e-mail",
        "reset_password": "SombaTeka — réinitialisation du mot de passe",
    }
    intros = {
        "login": "Votre code de connexion SombaTeka :",
        "register": "Pour confirmer votre inscription, entrez ce code :",
        "reset_password": "Pour réinitialiser votre mot de passe, entrez ce code :",
    }
    subject = subjects.get(purpose, subjects["login"])
    intro = intros.get(purpose, intros["login"])
    text = (
        f"{intro} {code}\n\n"
        f"Valide 10 minutes. Ne le partagez avec personne.\n\n"
        f"— Équipe SombaTeka"
    )
    html = _html_wrapper(
        subject,
        email_h1("Votre code de vérification")
        + email_p(intro)
        + email_code(code)
        + email_callout(
            "Ce code est valide <strong>10 minutes</strong>. "
            "Ne le partagez avec personne — l'équipe SombaTeka ne vous le "
            "demandera jamais.",
            kind="warning",
        )
        + email_p(
            "Vous n'êtes pas à l'origine de cette demande ? "
            "Ignorez simplement cet e-mail.",
            muted=True,
        ),
    )
    ayeba_type = {
        "login": "otp",
        "register": "verify",
        "verify_email": "verify",
        "reset_password": "reset",
    }.get(purpose, "otp")
    return send_email_async(
        email,
        subject,
        text,
        html_body=html,
        email_type=ayeba_type,
        template_data={"code": code, "ttl": "10 min"},
        idempotency_key=f"sombateka:{ayeba_type}:{email}:{code}",
    )


def send_user_notification_email(
    *,
    email: str,
    title: str,
    body: str,
    email_type: str = "notification",
) -> bool:
    subject = f"SombaTeka — {title}"
    html = _html_wrapper(
        subject,
        email_h1(title)
        + email_p(body.replace(chr(10), "<br>"))
        + email_cta(settings.public_base_url, "Ouvrir SombaTeka", center=False)
        + email_signature(),
    )
    return send_email_async(email, subject, body, html_body=html, email_type=email_type)


def notify_admin_alert(*, subject: str, body: str) -> int:
    """Envoie une alerte aux emails admin configurés. Retourne le nombre d'envois réussis."""
    recipients = settings.admin_alert_email_list()
    if not recipients:
        logger.debug("No admin alert emails configured — skipping: %s", subject)
        return 0

    sent = 0
    panel_url = f"{settings.public_base_url.rstrip('/')}/admin/dashboard"
    full_body = f"{body.strip()}\n\nPanneau admin : {panel_url}"
    html = _html_wrapper(
        subject,
        email_badge("Alerte interne", kind="warning")
        + email_h1(subject)
        + email_p(body.strip().replace(chr(10), "<br>"))
        + email_cta(panel_url, "Ouvrir le panneau admin", center=False),
        preheader=subject,
    )
    for addr in recipients:
        if send_email_async(addr, f"[Admin SombaTeka] {subject}", full_body, html_body=html, email_type="alert"):
            sent += 1
    return sent


def _send_smtp(to: str, subject: str, text_body: str, html_body: str,
               from_addr: str, reply_to: str) -> bool:
    if not settings.smtp_host:
        logger.error("SMTP host missing")
        return False
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["Reply-To"] = reply_to
    msg["To"] = to
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    try:
        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20) as server:
                if settings.smtp_user:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.sendmail(from_addr, [to], msg.as_string())
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
                if settings.smtp_use_tls:
                    server.starttls()
                if settings.smtp_user:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.sendmail(from_addr, [to], msg.as_string())
        return True
    except Exception as exc:
        logger.exception("SMTP email failed: %s", exc)
        return False


def _send_resend(to: str, subject: str, text_body: str, html_body: str,
                 from_addr: str, reply_to: str) -> bool:
    if not settings.resend_api_key:
        logger.error("Resend API key missing")
        return False
    payload = {
        "from": from_addr,
        "reply_to": [reply_to],
        "to": [to],
        "subject": subject,
        "text": text_body,
        "html": html_body,
    }
    try:
        with httpx.Client(timeout=20.0) as client:
            r = client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            r.raise_for_status()
        return True
    except httpx.HTTPStatusError as exc:
        body = exc.response.text[:500] if exc.response is not None else ""
        logger.error("Resend email failed HTTP %s: %s", exc.response.status_code if exc.response else "?", body)
        return False
    except Exception as exc:
        logger.exception("Resend email failed: %s", exc)
        return False


def _send_ayeba(
    to: str,
    subject: str,
    text_body: str,
    html_body: str,
    *,
    email_type: str,
    template_data: dict | None,
    idempotency_key: str | None,
    from_addr: str,
    reply_to: str,
) -> bool:
    """Envoi via le service central Ayeba Mail (POST /api/mail/transactional).

    Contrat : {app, type, to, locale, data, idempotencyKey} — 200 + {"queued": true}.
    Un seul retry sur erreur réseau/timeout, avec la MÊME clé d'idempotence.
    Ne jamais logger `data` (peut contenir codes/tokens).
    """
    if not settings.ayeba_mail_key:
        logger.error("Ayeba Mail key missing (AYEBA_MAIL_KEY)")
        return False

    url = f"{settings.ayeba_mail_url.rstrip('/')}/api/mail/transactional"
    # Types connus des templates Ayeba ; le reste retombe sur le générique
    # ("billing" → "receipt" car ce sont les emails d'argent).
    ayeba_type = (
        email_type
        if email_type in {"otp", "verify", "reset", "receipt", "notification", "welcome", "alert"}
        else ("receipt" if email_type == "billing" else "notification")
    )
    # Rôle d'expéditeur attendu par ayeba (TX_FROM_<APP>_<SENDER>) — lettres
    # uniquement, 2-20 car. ; les rôles non listés retombent sur le défaut.
    sender_tag = {
        "otp": "securite", "verify": "securite", "reset": "securite",
        "billing": "facturation", "receipt": "facturation",
        "order": "commandes", "message": "messagerie", "pro": "vendeurs",
        "moderation": "moderation", "digest": "news", "welcome": "hello",
        "support": "support", "alert": "alertes",
    }.get(email_type)
    data = {"subject": subject, "text": text_body, "html": html_body, **(template_data or {})}
    if sender_tag:
        data["sender"] = sender_tag
    # replyTo : adresse NUE exigée par ayeba (regex stricte, pas de nom affiché)
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", reply_to)
    if m:
        data["replyTo"] = m.group(0)
    payload = {
        "app": "sombateka",
        "type": ayeba_type,
        "to": to,
        "locale": "fr",
        "data": data,
        "idempotencyKey": idempotency_key or f"sombateka:{email_type}:{to}:{uuid4().hex}",
    }
    headers = {"Authorization": f"Bearer {settings.ayeba_mail_key}"}

    def _post() -> httpx.Response:
        # L'API Ayeba met ~5-7 s à répondre : timeout généreux sinon tout tombe.
        r = httpx.post(url, headers=headers, json=payload, timeout=12)
        r.raise_for_status()
        return r

    try:
        try:
            response = _post()
        except httpx.TransportError:
            # Timeout / erreur réseau → une seconde tentative, même clé (idempotent)
            logger.warning("Ayeba Mail timeout/réseau (%s → %s) — retry même clé", email_type, to)
            response = _post()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code if exc.response else 0
        if status == 429 or status >= 500:
            # Fenêtre anti-spam ou panne provider → retry par la tâche Celery
            raise EmailTransientError(f"Ayeba Mail HTTP {status}") from exc
        logger.error("Ayeba Mail HTTP %s", status)
        return False
    except Exception as exc:
        logger.exception("Ayeba Mail failed: %s", exc)
        return False

    try:
        body = response.json()
    except ValueError:
        body = {}
    # 200 = queued confirmé ; 201/202 = accepté pour traitement ultérieur
    if response.status_code in (200, 201, 202):
        if response.status_code == 200 and not body.get("queued"):
            logger.warning("Ayeba Mail 200 sans queued: %s", list(body)[:5])
        return True
    logger.error("Ayeba Mail réponse inattendue HTTP %s", response.status_code)
    return False
