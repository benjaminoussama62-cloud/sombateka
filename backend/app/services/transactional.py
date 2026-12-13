"""Emails transactionnels utilisateur (bienvenue, commandes, paiements, rappels).

Chaque fonction envoie via `send_email` → provider configuré (Ayeba en prod,
secours Resend/SMTP). Jamais d'exception vers l'appelant : un email raté ne doit
jamais bloquer une commande ou une inscription.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.models import CartItem, Listing, Order, User
from app.services.email import (
    _html_wrapper,
    email_badge,
    email_callout,
    email_code,
    email_cta,
    email_h1,
    email_kv,
    email_list,
    email_p,
    email_signature,
    email_status_icon,
    email_steps,
    send_email_async,
)
from app.settings import settings

logger = logging.getLogger(__name__)


def _fmt_cdf(amount: int | None) -> str:
    if amount is None:
        return "—"
    return f"{amount:,}".replace(",", " ") + " FC"


def _name(user: User) -> str:
    return (user.display_name or "").strip() or "client(e)"


def _order_ref(order: Order) -> str:
    return f"ST-{order.id:06d}"


_ORDER_STEPS = ["Commande", "Paiement", "Remise", "Finalisé"]


def _listing_url(listing: Listing) -> str:
    return f"{settings.public_base_url.rstrip('/')}/listings/{listing.id}"


def _cta(url: str, label: str) -> str:
    return email_cta(url, label)


def _send(
    user: User,
    *,
    email_type: str,
    subject: str,
    text: str,
    html_body: str,
    data: dict | None = None,
    key: str,
    require_verified: bool = False,
) -> bool:
    """Envoi transactionnel protégé. `require_verified=True` pour les rappels/
    digest (ne pas spammer des adresses déclarées non vérifiées)."""
    if not user.email:
        return False
    if require_verified and not user.email_verified:
        return False
    try:
        return send_email_async(
            user.email,
            subject,
            text,
            html_body=_html_wrapper(subject, html_body, preheader=subject),
            email_type=email_type,
            template_data=data or {},
            idempotency_key=f"sombateka:{email_type}:{key}",
        )
    except Exception:
        logger.exception("Email transactionnel %s échoué (user %s)", email_type, user.id)
        return False


# ---------------------------------------------------------------------------
# Bienvenue — après vérification de l'adresse email
# ---------------------------------------------------------------------------

def send_welcome_email(user: User) -> bool:
    name = _name(user)
    url = settings.public_base_url.rstrip("/")
    subject = "Bienvenue sur SombaTeka"
    text = (
        f"Bonjour {name},\n\n"
        "Votre adresse e-mail est confirmée et votre compte SombaTeka est actif.\n\n"
        "SombaTeka est la marketplace congolaise qui sécurise vos achats : vos "
        "paiements sont conservés en séquestre jusqu'à ce que vous confirmiez "
        "la réception de l'article — vendeur payé, acheteur protégé.\n\n"
        "Vous pouvez dès maintenant : parcourir des milliers d'annonces dans "
        "toute la RDC, contacter les vendeurs via la messagerie sécurisée, et "
        "publier vos propres articles en quelques minutes.\n\n"
        "Conseil : complétez votre profil pour inspirer confiance aux vendeurs "
        "et activer toutes les fonctionnalités.\n\n"
        f"— L'équipe SombaTeka\n{url}"
    )
    html = (
        email_badge("Compte activé", kind="success")
        + email_h1(f"Bienvenue, {name} !")
        + email_p(
            "Votre adresse e-mail est confirmée et votre compte "
            "<strong>SombaTeka</strong> est désormais actif — bienvenue sur la "
            "marketplace congolaise qui sécurise vos achats."
        )
        + email_callout(
            "<strong>Ce qui rend SombaTeka différent :</strong> vos paiements "
            "sont conservés en <strong>séquestre</strong> et ne sont reversés "
            "au vendeur qu'après votre confirmation de réception. Acheteur "
            "protégé, vendeur payé — tout le monde y gagne.",
            kind="info",
        )
        + email_p("Vous pouvez dès maintenant :")
        + email_list([
            "Parcourir des milliers d'annonces dans toute la RDC — électronique, "
            "mode, maison, véhicules et plus",
            "Contacter les vendeurs via notre messagerie sécurisée, sans "
            "jamais exposer votre numéro",
            "Publier vos propres articles en quelques minutes, avec photos",
            "Payer en toute sécurité par Mobile Money (MTN, Orange)",
        ])
        + email_p(
            "Conseil : complétez votre profil pour inspirer confiance aux "
            "vendeurs et débloquer toutes les fonctionnalités.",
            muted=True,
        )
        + _cta(url, "Découvrir SombaTeka")
        + email_signature()
    )
    return _send(
        user, email_type="welcome", subject=subject, text=text, html_body=html,
        data={"name": name}, key=f"welcome:{user.id}",
    )


# ---------------------------------------------------------------------------
# Commandes
# ---------------------------------------------------------------------------

def send_order_created_buyer(order: Order, listing: Listing, buyer: User) -> bool:
    name, ref = _name(buyer), _order_ref(order)
    amount = _fmt_cdf(order.amount_cdf)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Commande {ref} enregistrée"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre commande {ref} pour « {listing.title} » ({amount}) a bien été enregistrée.\n\n"
        "Prochaine étape : procédez au paiement sécurisé. Les fonds sont conservés "
        "en séquestre jusqu'à confirmation de réception de l'article.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_steps(_ORDER_STEPS, 1)
        + email_h1(f"Commande {ref} enregistrée")
        + email_p(f"Bonjour <strong>{name}</strong>, votre commande a bien été "
                  "enregistrée :")
        + email_kv([
            ("Article", listing.title),
            ("Montant", amount),
            ("Ville", listing.city),
        ])
        + email_callout(
            "<strong>Prochaine étape :</strong> procédez au paiement sécurisé. "
            "Vos fonds seront conservés en séquestre et reversés au vendeur "
            "uniquement après votre confirmation de réception de l'article.",
        )
        + email_p("<strong>Comment se déroule votre achat :</strong>")
        + email_list([
            "Vous payez en ligne — le montant part en séquestre, pas chez le vendeur",
            "Le vendeur vous remet l'article (remise en main propre ou livraison)",
            "Vous confirmez la réception dans l'application",
            "Seulement alors, le vendeur est payé",
        ])
        + email_p(
            "Si l'article ne correspond pas ou n'arrive pas, votre argent vous "
            "est restitué intégralement.",
            muted=True,
        )
        + _cta(url, "Suivre ma commande")
        + email_signature()
    )
    return _send(
        buyer, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title, "amount": order.amount_cdf},
        key=f"order_created:{order.id}",
    )


def send_new_order_seller(order: Order, listing: Listing, seller: User) -> bool:
    name, ref = _name(seller), _order_ref(order)
    amount = _fmt_cdf(order.amount_cdf)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Nouvelle commande {ref} — {listing.title}"
    text = (
        f"Bonjour {name},\n\n"
        f"Vous avez reçu une commande {ref} pour « {listing.title} » ({amount}).\n\n"
        "L'acheteur doit maintenant procéder au paiement sécurisé. Vous serez "
        "notifié dès que les fonds seront placés en séquestre.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_badge("Nouvelle vente", kind="info")
        + email_h1(f"Commande {ref} reçue")
        + email_p(f"Bonjour <strong>{name}</strong>, vous avez reçu une nouvelle "
                  "commande :")
        + email_kv([
            ("Article", listing.title),
            ("Montant", amount),
        ])
        + email_callout(
            "<strong>Attendez le paiement.</strong> L'acheteur doit maintenant "
            "procéder au paiement sécurisé. Vous serez notifié dès que les fonds "
            "seront placés en séquestre — ne préparez la remise qu'à ce "
            "moment-là.",
            kind="warning",
        )
        + email_p("<strong>Comment se déroule votre vente :</strong>")
        + email_list([
            "L'acheteur paie — les fonds partent en séquestre SombaTeka",
            "Vous êtes notifié et organisez la remise avec l'acheteur",
            "L'acheteur confirme la réception dans l'application",
            "Vous recevez votre argent sur votre compte Mobile Money",
        ])
        + email_p(
            "Répondez rapidement à l'acheteur — les vendeurs réactifs vendent "
            "plus vite et obtiennent de meilleurs avis.",
            muted=True,
        )
        + _cta(url, "Voir la commande")
        + email_signature()
    )
    return _send(
        seller, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title, "amount": order.amount_cdf},
        key=f"new_order_seller:{order.id}",
    )


# ---------------------------------------------------------------------------
# Paiement (séquestre) — reçu acheteur + notification vendeur
# ---------------------------------------------------------------------------

def send_payment_receipt(order: Order, listing: Listing, buyer: User) -> bool:
    """Reçu officiel : fonds sécurisés en séquestre (= 'facture' côté acheteur)."""
    name, ref = _name(buyer), _order_ref(order)
    amount = _fmt_cdf(order.amount_cdf)
    payment_ref = order.payment_reference or ref
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Reçu de paiement {ref} — SombaTeka"
    text = (
        f"Bonjour {name},\n\n"
        f"Paiement confirmé pour la commande {ref}.\n\n"
        f"Article : {listing.title}\n"
        f"Montant : {amount}\n"
        f"Référence : {payment_ref}\n\n"
        "Vos fonds sont conservés en séquestre. Le vendeur est informé et prépare "
        "la remise de votre article. Le versement n'intervient qu'après votre "
        "confirmation de réception.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("success")
        + email_badge("Paiement confirmé", kind="success")
        + email_h1(f"Reçu de paiement {ref}")
        + email_steps(_ORDER_STEPS, 2)
        + email_p(f"Bonjour <strong>{name}</strong>, votre paiement a été "
                  "confirmé. Voici votre reçu :")
        + email_kv([
            ("Commande", ref),
            ("Article", listing.title),
            ("Montant", amount),
            ("Référence paiement", payment_ref),
        ])
        + email_callout(
            "Vos fonds sont <strong>conservés en séquestre</strong>. Le versement "
            "au vendeur n'intervient qu'après votre confirmation de réception "
            "de l'article — vous gardez le contrôle total.",
        )
        + email_p("<strong>Prochaines étapes :</strong>")
        + email_list([
            "Le vendeur prépare la remise de votre article",
            "Vous recevez un code de remise — gardez-le précieusement",
            "À la réception : vérifiez l'article puis communiquez le code "
            "au vendeur UNIQUEMENT si tout est conforme",
            "En cas de problème, ouvrez un litige — vos fonds restent bloqués",
        ])
        + _cta(url, "Suivre ma commande")
        + email_p("Conservez ce reçu — il fait office de justificatif de paiement "
                  "en cas de litige ou de réclamation.",
                  muted=True)
        + email_signature()
    )
    return _send(
        buyer, email_type="receipt", subject=subject, text=text, html_body=html,
        data={
            "order_ref": ref, "title": listing.title, "amount": order.amount_cdf,
            "payment_ref": payment_ref,
        },
        key=f"receipt:{order.id}",
    )


def send_payment_failed(order: Order, listing: Listing, buyer: User) -> bool:
    """Paiement Mobile Money échoué / refusé — l'acheteur doit être averti
    immédiatement : sa commande est annulée mais il peut recommencer."""
    name, ref = _name(buyer), _order_ref(order)
    amount = _fmt_cdf(order.amount_cdf)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Paiement non abouti — commande {ref}"
    text = (
        f"Bonjour {name},\n\n"
        f"Le paiement de {amount} pour « {listing.title} » (commande {ref}) n'a pas abouti. "
        "Aucun montant ne vous a été débité.\n\n"
        "Causes fréquentes : solde Mobile Money insuffisant, demande expirée ou refusée "
        "sur votre téléphone, ou interruption réseau.\n\n"
        "Vous pouvez relancer la commande et réessayer le paiement depuis l'application.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_badge("Paiement non abouti", kind="danger")
        + email_h1(f"Paiement non abouti — {ref}")
        + email_p(
            f"Bonjour <strong>{name}</strong>, le paiement de "
            f"<strong>{amount}</strong> pour «&nbsp;{listing.title}&nbsp;» "
            f"(commande <strong>{ref}</strong>) n'a pas abouti."
        )
        + email_callout(
            "<strong>Aucun montant n'a été débité</strong> de votre compte.",
            kind="success",
        )
        + email_p("<strong>Causes fréquentes :</strong>")
        + email_list([
            "Solde Mobile Money insuffisant",
            "Demande de paiement expirée ou refusée sur votre téléphone",
            "Interruption réseau pendant la validation",
        ])
        + email_p(
            "Vous pouvez relancer la commande et réessayer le paiement à tout "
            "moment — l'article reste disponible tant qu'aucune autre commande "
            "n'est payée."
        )
        + _cta(url, "Réessayer le paiement")
        + email_p("Besoin d'aide ? Répondez à cet e-mail ou contactez le support.",
                  muted=True)
        + email_signature()
    )
    return _send(
        buyer, email_type="billing", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title, "amount": order.amount_cdf},
        key=f"payment_failed:{order.id}",
    )


def send_seller_payment_secured(order: Order, listing: Listing, seller: User) -> bool:
    name, ref = _name(seller), _order_ref(order)
    amount = _fmt_cdf(order.amount_cdf)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Paiement sécurisé — préparez la commande {ref}"
    text = (
        f"Bonjour {name},\n\n"
        f"Le paiement de {amount} pour « {listing.title} » (commande {ref}) est "
        "désormais sécurisé en séquestre.\n\n"
        "Vous pouvez procéder à la remise de l'article. Les fonds vous seront "
        "versés après confirmation de réception par l'acheteur.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("success")
        + email_badge("Fonds sécurisés", kind="success")
        + email_h1(f"Préparez la commande {ref}")
        + email_p(
            f"Bonjour <strong>{name}</strong>, le paiement de "
            f"<strong>{amount}</strong> pour «&nbsp;{listing.title}&nbsp;» "
            f"(commande {ref}) est désormais sécurisé en séquestre."
        )
        + email_callout(
            "<strong>Vous pouvez procéder à la remise de l'article.</strong> "
            "Les fonds vous seront versés après confirmation de réception par "
            "l'acheteur.",
        )
        + email_p("<strong>Comment finaliser la vente :</strong>")
        + email_list([
            "Contactez l'acheteur dans la messagerie pour convenir du rendez-vous",
            "Remettez l'article et demandez son <strong>code de remise</strong> "
            "à l'acheteur",
            "Saisissez le code dans l'application — il prouve la remise",
            "Le versement vers votre Mobile Money est déclenché automatiquement",
        ])
        + email_p(
            "Remettez l'article dans les délais : un dépassement déclenche "
            "l'alerte de notre équipe de médiation.",
            muted=True,
        )
        + _cta(url, "Voir la commande")
        + email_signature()
    )
    return _send(
        seller, email_type="billing", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title, "amount": order.amount_cdf},
        key=f"seller_paid:{order.id}",
    )


# ---------------------------------------------------------------------------
# Finalisation / remboursement
# ---------------------------------------------------------------------------

def send_order_completed_buyer(order: Order, listing: Listing, buyer: User) -> bool:
    name, ref = _name(buyer), _order_ref(order)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Commande {ref} finalisée — merci"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre commande {ref} pour « {listing.title} » est finalisée. "
        "Les fonds ont été reversés au vendeur.\n\n"
        "Merci de votre confiance. N'hésitez pas à laisser un avis pour aider "
        "la communauté SombaTeka.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("success")
        + email_badge("Commande finalisée", kind="success")
        + email_h1(f"Merci, {name} !")
        + email_steps(_ORDER_STEPS, 3)
        + email_p(
            f"Votre commande <strong>{ref}</strong> pour «&nbsp;{listing.title}&nbsp;» "
            "est finalisée. Les fonds ont été reversés au vendeur."
        )
        + email_p(
            "Merci de votre confiance — votre achat a contribué à une "
            "marketplace plus sûre pour tous."
        )
        + email_callout(
            "<strong>Un dernier geste :</strong> laissez un avis sur le "
            "vendeur — 30 secondes qui aident toute la communauté à "
            "reconnaître les bons vendeurs.",
            kind="info",
        )
        + _cta(url, "Laisser un avis")
        + email_signature()
    )
    return _send(
        buyer, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title}, key=f"completed_b:{order.id}",
    )


def send_order_completed_seller(order: Order, listing: Listing, seller: User, *, amount_cdf: int | None = None) -> bool:
    name, ref = _name(seller), _order_ref(order)
    amount = _fmt_cdf(amount_cdf if amount_cdf is not None else order.amount_cdf)
    url = f"{settings.public_base_url.rstrip('/')}/wallet"
    subject = f"Vente finalisée {ref} — versement programmé"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre vente « {listing.title} » (commande {ref}) est finalisée. "
        f"Un versement de {amount} est programmé vers votre compte.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("success")
        + email_badge("Vente finalisée", kind="success")
        + email_h1(f"Vente {ref} finalisée")
        + email_p(
            f"Bonjour <strong>{name}</strong>, votre vente "
            f"«&nbsp;{listing.title}&nbsp;» (commande {ref}) est finalisée."
        )
        + email_kv([
            ("Article vendu", listing.title),
            ("Versement programmé", amount),
        ])
        + email_callout(
            "Le versement arrive sur votre compte <strong>Mobile Money</strong> "
            "— le montant correspond au prix de vente moins la commission "
            "SombaTeka. Le détail de la transaction est visible dans votre "
            "portefeuille.",
        )
        + email_p(
            "Encouragez votre acheteur à laisser un avis : les vendeurs bien "
            "notés vendent significativement plus vite.",
            muted=True,
        )
        + _cta(url, "Voir mon portefeuille")
        + email_signature()
    )
    return _send(
        seller, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title, "amount": amount_cdf},
        key=f"completed_s:{order.id}",
    )


def send_payout_completed(seller: User, *, amount_cdf: int, order_ref: str, title: str) -> bool:
    """Reversement vendeur exécuté — 'vous avez été payé'."""
    name = _name(seller)
    amount = _fmt_cdf(amount_cdf)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Reversement effectué — {amount} ({order_ref})"
    text = (
        f"Bonjour {name},\n\n"
        f"Le reversement de {amount} pour « {title} » ({order_ref}) a été exécuté "
        "sur votre compte Mobile Money.\n\n"
        "Le détail de la transaction est disponible dans votre espace vendeur.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_badge("Reversement effectué", kind="success")
        + email_h1(f"Vous avez été payé — {amount}")
        + email_p(
            f"Bonjour <strong>{name}</strong>, votre reversement de "
            f"<strong>{amount}</strong> pour «&nbsp;{title}&nbsp;» "
            f"(<strong>{order_ref}</strong>) a été exécuté sur votre compte "
            "Mobile Money."
        )
        + email_callout(
            "Ce montant correspond au prix de vente moins la commission "
            "SombaTeka. Le détail complet de la transaction (montant brut, "
            "commission, net versé) est disponible dans votre espace vendeur.",
        )
        + email_p(
            "Si le versement n'apparaît pas sur votre compte Mobile Money "
            "sous 24 h, contactez notre support — nous tracerons la "
            "transaction avec l'opérateur.",
            muted=True,
        )
        + _cta(url, "Voir mes ventes")
        + email_signature()
    )
    return _send(
        seller, email_type="billing", subject=subject, text=text, html_body=html,
        data={"order_ref": order_ref, "amount": amount_cdf},
        key=f"payout:{order_ref}:{seller.id}",
    )


def send_order_refunded(order: Order, listing: Listing, buyer: User) -> bool:
    name, ref = _name(buyer), _order_ref(order)
    amount = _fmt_cdf(order.amount_cdf)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Remboursement {ref} — {amount}"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre commande {ref} pour « {listing.title} » a été remboursée.\n\n"
        f"Montant : {amount}\n"
        "Le remboursement est effectué via votre moyen de paiement d'origine "
        "(délai selon l'opérateur).\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_badge("Remboursement", kind="info")
        + email_h1(f"Remboursement {ref}")
        + email_p(
            f"Bonjour <strong>{name}</strong>, votre commande "
            f"<strong>{ref}</strong> pour «&nbsp;{listing.title}&nbsp;» "
            "a été remboursée."
        )
        + email_kv([("Montant remboursé", amount)])
        + email_callout(
            "Le remboursement est effectué via votre moyen de paiement "
            "d'origine — le délai dépend de votre opérateur Mobile Money "
            "(généralement 24 à 72 h).",
        )
        + email_p(
            "Si le montant n'apparaît pas sous 72 h, répondez à cet e-mail : "
            "notre équipe tracera la transaction auprès de l'opérateur.",
            muted=True,
        )
        + _cta(url, "Voir mes commandes")
        + email_signature()
    )
    return _send(
        buyer, email_type="billing", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title, "amount": order.amount_cdf},
        key=f"refund:{order.id}",
    )


# ---------------------------------------------------------------------------
# Rappels (adresses vérifiées uniquement)
# ---------------------------------------------------------------------------

def send_unread_messages_reminder(user: User, *, count: int, senders: list[str]) -> bool:
    name = _name(user)
    url = f"{settings.public_base_url.rstrip('/')}/messages"
    who = ", ".join(senders[:3]) + ("…" if len(senders) > 3 else "")
    plural = "s" if count > 1 else ""
    subject = f"{count} message{plural} non lu{plural} vous attend{plural}"
    text = (
        f"Bonjour {name},\n\n"
        f"Vous avez {count} message{plural} non lu{plural} de la part de {who}.\n\n"
        "Répondez vite — une réponse rapide fait la différence sur une marketplace.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_h1(f"{count} message{plural} non lu{plural}")
        + email_p(
            f"Bonjour <strong>{name}</strong>, vous avez "
            f"<strong>{count} message{plural} non lu{plural}</strong> "
            f"de la part de {who}."
        )
        + email_callout(
            "Une réponse rapide fait souvent la différence entre une vente "
            "conclue et une occasion manquée — sur SombaTeka, les vendeurs "
            "qui répondent en moins d'une heure concluent nettement plus "
            "de transactions.",
        )
        + _cta(url, "Lire mes messages")
        + email_signature()
    )
    return _send(
        user, email_type="message", subject=subject, text=text, html_body=html,
        data={"count": count, "senders": senders}, key=f"msgrem:{user.id}",
        require_verified=True,
    )


def send_cart_reminder(user: User, *, items: list[CartItem]) -> bool:
    name = _name(user)
    url = f"{settings.public_base_url.rstrip('/')}/cart"
    titles = [i.listing.title for i in items if i.listing][:3]
    total = sum((i.listing.price_cdf or 0) * i.quantity for i in items if i.listing)
    count = len(items)
    subject = "Votre panier vous attend"
    text = (
        f"Bonjour {name},\n\n"
        f"{count} article(s) vous attendent dans votre panier : "
        f"{', '.join(titles)}{'…' if count > 3 else ''}.\n\n"
        f"Total estimé : {_fmt_cdf(total)}\n\n"
        "Les articles populaires partent vite — finalisez votre commande.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_h1("Votre panier vous attend")
        + email_p(
            f"Bonjour <strong>{name}</strong>, <strong>{count} article(s)</strong> "
            "vous attendent dans votre panier :"
        )
        + email_list(titles + (["…"] if count > 3 else []))
        + email_kv([("Total estimé", _fmt_cdf(total))])
        + email_callout(
            "Les articles populaires partent vite — ne les laissez pas passer. "
            "En finalisant maintenant, votre paiement est sécurisé en "
            "<strong>séquestre</strong> : le vendeur n'est payé qu'après "
            "votre confirmation de réception.",
            kind="warning",
        )
        + _cta(url, "Finaliser ma commande")
        + email_signature()
    )
    return _send(
        user, email_type="digest", subject=subject, text=text, html_body=html,
        data={"count": count, "titles": titles, "total": total}, key=f"cart:{user.id}",
        require_verified=True,
    )


def send_weekly_digest(user: User, *, new_count: int, sample_titles: list[str]) -> bool:
    """Nouveautés de la semaine (uniquement adresses vérifiées)."""
    if new_count <= 0:
        return False
    name = _name(user)
    url = settings.public_base_url.rstrip("/")
    subject = f"{new_count} nouvelles annonces cette semaine"
    text = (
        f"Bonjour {name},\n\n"
        f"{new_count} nouvelles annonces ont été publiées sur SombaTeka cette semaine.\n\n"
        f"À la une : {', '.join(sample_titles[:3])}\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_h1(f"{new_count} nouvelles annonces cette semaine")
        + email_p(
            f"Bonjour <strong>{name}</strong>, <strong>{new_count} nouvelles "
            "annonces</strong> ont été publiées sur SombaTeka cette semaine."
        )
        + email_p("À la une cette semaine :")
        + email_list(sample_titles[:3])
        + email_callout(
            "Chaque achat sur SombaTeka est protégé par le <strong>séquestre "
            "sécurisé</strong> — vous ne payez le vendeur qu'après réception "
            "conforme de l'article.",
        )
        + _cta(url, "Voir les nouveautés")
        + email_signature()
    )
    return _send(
        user, email_type="digest", subject=subject, text=text, html_body=html,
        data={"count": new_count, "titles": sample_titles}, key=f"digest:{user.id}",
        require_verified=True,
    )


# ---------------------------------------------------------------------------
# Annulation de commande
# ---------------------------------------------------------------------------

def send_order_cancelled_buyer(order: Order, listing: Listing, buyer: User) -> bool:
    name, ref = _name(buyer), _order_ref(order)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Commande {ref} annulée"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre commande {ref} pour « {listing.title} » a été annulée. "
        "Aucun montant ne vous a été débité.\n\n"
        "L'article redevient disponible pour d'autres acheteurs.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("info")
        + email_badge("Commande annulée", kind="info")
        + email_h1(f"Commande {ref} annulée")
        + email_p(
            f"Bonjour <strong>{name}</strong>, votre commande "
            f"<strong>{ref}</strong> pour «&nbsp;{listing.title}&nbsp;» "
            "a été annulée."
        )
        + email_callout(
            "<strong>Aucun montant n'a été débité</strong> de votre compte.",
            kind="success",
        )
        + email_p(
            "L'article redevient disponible pour d'autres acheteurs. "
            "Vous pouvez passer une nouvelle commande à tout moment."
        )
        + _cta(url, "Voir mes commandes")
        + email_signature()
    )
    return _send(
        buyer, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title}, key=f"cancel_b:{order.id}",
    )


def send_order_cancelled_seller(order: Order, listing: Listing, seller: User) -> bool:
    name, ref = _name(seller), _order_ref(order)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Commande {ref} annulée par l'acheteur"
    text = (
        f"Bonjour {name},\n\n"
        f"La commande {ref} pour « {listing.title} » a été annulée par l'acheteur "
        "avant paiement.\n\n"
        "Votre annonce redevient disponible pour les autres acheteurs.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_badge("Commande annulée", kind="info")
        + email_h1(f"Commande {ref} annulée")
        + email_p(
            f"Bonjour <strong>{name}</strong>, la commande <strong>{ref}</strong> "
            f"pour «&nbsp;{listing.title}&nbsp;» a été annulée par l'acheteur "
            "avant paiement."
        )
        + email_callout(
            "Votre annonce redevient disponible pour les autres acheteurs.",
        )
        + _cta(url, "Voir mes ventes")
        + email_signature()
    )
    return _send(
        seller, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title}, key=f"cancel_s:{order.id}",
    )


# ---------------------------------------------------------------------------
# Litiges (disputes)
# ---------------------------------------------------------------------------

def send_dispute_opened(user: User, order: Order, listing: Listing, *, is_opener: bool) -> bool:
    """Litige ouvert : accusé à l'ouvreur + alerte à l'autre partie."""
    name, ref = _name(user), _order_ref(order)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Litige ouvert — commande {ref}"
    if is_opener:
        intro = (
            "Votre litige concernant la commande "
            f"<strong>{ref}</strong> («&nbsp;{listing.title}&nbsp;») a bien été "
            "enregistré."
        )
        detail = (
            "Notre équipe de médiation examine le dossier et revient vers vous "
            "rapidement. Les fonds restent <strong>bloqués en séquestre</strong> "
            "pendant l'examen — aucun versement ne sera effectué."
        )
        text_intro = f"Votre litige sur la commande {ref} (« {listing.title} ») a bien été enregistré."
    else:
        intro = (
            "Un litige a été ouvert sur la commande "
            f"<strong>{ref}</strong> («&nbsp;{listing.title}&nbsp;»)."
        )
        detail = (
            "Notre équipe de médiation examine le dossier. Vous pouvez apporter "
            "vos éléments dans le fil de la commande. Les fonds restent "
            "<strong>bloqués en séquestre</strong> pendant l'examen."
        )
        text_intro = f"Un litige a été ouvert sur la commande {ref} (« {listing.title} »)."
    text = (
        f"Bonjour {name},\n\n{text_intro}\n\n"
        "Les fonds restent bloqués en séquestre pendant l'examen par notre équipe "
        "de médiation.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("warning")
        + email_badge("Litige en cours", kind="warning")
        + email_h1(f"Litige — commande {ref}")
        + email_p(f"Bonjour <strong>{name}</strong>, {intro}")
        + email_callout(detail, kind="warning")
        + _cta(url, "Suivre le litige")
        + email_signature()
    )
    return _send(
        user, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title, "is_opener": is_opener},
        key=f"dispute_open:{order.id}:{user.id}:{int(is_opener)}",
    )


def send_dispute_resolved(user: User, order: Order, listing: Listing, *, outcome: str) -> bool:
    """Litige tranché par l'équipe. outcome: 'refund' | 'payout'."""
    name, ref = _name(user), _order_ref(order)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    amount = _fmt_cdf(order.amount_cdf)
    refund = outcome == "refund"
    subject = f"Litige résolu — commande {ref}"
    verdict = (
        f"Après examen, notre équipe de médiation a tranché le litige de la "
        f"commande <strong>{ref}</strong> («&nbsp;{listing.title}&nbsp;») : "
        + ("<strong>remboursement de l'acheteur</strong>." if refund
           else "<strong>versement au vendeur</strong>.")
    )
    text = (
        f"Bonjour {name},\n\n"
        f"Le litige de la commande {ref} (« {listing.title} ») a été résolu : "
        f"{'remboursement acheteur' if refund else 'versement vendeur'} "
        f"({amount}).\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("info")
        + email_badge("Litige résolu", kind="info")
        + email_h1(f"Litige résolu — {ref}")
        + email_p(f"Bonjour <strong>{name}</strong>, {verdict}")
        + email_kv([
            ("Commande", ref),
            ("Article", listing.title),
            ("Montant", amount),
            ("Décision", "Remboursement acheteur" if refund else "Versement vendeur"),
        ])
        + email_p(
            "Si vous n'êtes pas d'accord avec cette décision, répondez à cet "
            "e-mail pour faire réexaminer le dossier.",
            muted=True,
        )
        + _cta(url, "Voir la commande")
        + email_signature()
    )
    return _send(
        user, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title, "outcome": outcome},
        key=f"dispute_res:{order.id}:{user.id}:{outcome}",
    )


# ---------------------------------------------------------------------------
# Sécurité du compte
# ---------------------------------------------------------------------------

def send_password_changed(user: User) -> bool:
    name = _name(user)
    url = f"{settings.public_base_url.rstrip('/')}/security"
    support = "support@sombatekaonline.com"
    subject = "Votre mot de passe a été modifié"
    text = (
        f"Bonjour {name},\n\n"
        "Le mot de passe de votre compte SombaTeka vient d'être modifié.\n\n"
        f"Si ce n'était pas vous, contactez immédiatement {support}.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("success")
        + email_h1("Mot de passe modifié")
        + email_p(
            f"Bonjour <strong>{name}</strong>, le mot de passe de votre compte "
            "SombaTeka vient d'être modifié avec succès."
        )
        + email_callout(
            "<strong>Ce n'était pas vous ?</strong> Contactez immédiatement "
            "notre équipe : <a href='mailto:" + support + "' style='color:#2563eb'>"
            + support + "</a> — votre compte pourrait être compromis.",
            kind="danger",
        )
        + _cta(url, "Sécuriser mon compte")
        + email_signature()
    )
    return _send(
        user, email_type="otp", subject=subject, text=text, html_body=html,
        data={"name": name}, key=f"pwdchg:{user.id}",
    )


def send_new_login_alert(
    user: User,
    *,
    device_label: str | None = None,
    ip_address: str | None = None,
) -> bool:
    """Alerte NOUVEL appareil connecté — façon Google : appareil, date, IP,
    et action immédiate si ce n'était pas le propriétaire (révocation)."""
    name = _name(user)
    url = f"{settings.public_base_url.rstrip('/')}/security"
    support = "support@sombatekaonline.com"
    device = device_label or "Appareil inconnu"
    when = datetime.now(timezone.utc).strftime("%d/%m/%Y à %H:%M UTC")
    subject = "Nouvelle connexion à votre compte SombaTeka"
    rows = [("Appareil", device), ("Date", when)]
    if ip_address:
        rows.append(("Adresse IP", ip_address))
    text = (
        f"Bonjour {name},\n\n"
        f"Votre compte SombaTeka vient d'être connecté sur un nouvel appareil : "
        f"{device} ({when}).\n\n"
        "Si c'était vous, aucune action requise — cet appareil est désormais "
        "reconnu.\n\n"
        "Si ce N'ÉTAIT PAS vous : votre compte est peut-être compromis. "
        "Allez immédiatement dans Paramètres → Sécurité → Appareils connectés "
        "et révoquez toutes les autres sessions, puis changez votre mot de "
        f"passe. Notre équipe peut vous aider : {support}.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("info")
        + email_h1("Nouvelle connexion détectée")
        + email_p(
            f"Bonjour <strong>{name}</strong>, votre compte SombaTeka vient "
            "d'être connecté sur un <strong>nouvel appareil</strong> :"
        )
        + email_kv(rows)
        + email_callout(
            "<strong>C'était vous ?</strong> Aucune action requise — cet "
            "appareil est désormais reconnu et vous ne serez plus alerté "
            "pour celui-ci.",
        )
        + email_callout(
            "<strong>Ce n'était PAS vous ?</strong> Votre compte est peut-être "
            "compromis. Allez dans <strong>Paramètres → Sécurité → Appareils "
            "connectés</strong> et révoquez toutes les autres sessions — le "
            "voleur perdra l'accès immédiatement. Changez ensuite votre mot de "
            f"passe et contactez <a href='mailto:{support}' style='color:#2563eb'>"
            f"{support}</a>.",
            kind="danger",
        )
        + _cta(url, "Gérer mes appareils connectés")
        + email_signature()
    )
    return _send(
        user, email_type="otp", subject=subject, text=text, html_body=html,
        data={"name": name, "device": device, "ip": ip_address or ""},
        key=f"login:{user.id}:{device}:{int(__import__('time').time())}",
    )


# ---------------------------------------------------------------------------
# Vendeur professionnel (KYC)
# ---------------------------------------------------------------------------

def send_kyc_received(user: User, *, business_name: str) -> bool:
    name = _name(user)
    url = f"{settings.public_base_url.rstrip('/')}/kyc"
    subject = "Demande de compte pro reçue"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre demande de compte professionnel « {business_name} » a bien été reçue "
        "et est en cours d'examen par notre équipe.\n\n"
        "Délai habituel : 24 à 72 heures ouvrées. Nous vous contacterons si des "
        "documents complémentaires sont nécessaires.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("info")
        + email_badge("Dossier reçu", kind="info")
        + email_h1("Votre demande est en cours d'examen")
        + email_p(
            f"Bonjour <strong>{name}</strong>, votre demande de compte "
            f"professionnel <strong>« {business_name} »</strong> a bien été "
            "reçue et est en cours d'examen par notre équipe."
        )
        + email_kv([
            ("Entreprise", business_name),
            ("Statut", "En cours d'examen"),
            ("Délai habituel", "24–72 h ouvrées"),
        ])
        + email_callout(
            "Nous vous contacterons si des documents complémentaires sont "
            "nécessaires — surveillez votre messagerie.",
        )
        + _cta(url, "Suivre ma demande")
        + email_signature()
    )
    return _send(
        user, email_type="pro", subject=subject, text=text, html_body=html,
        data={"business_name": business_name}, key=f"kyc_recv:{user.id}",
    )


def send_kyc_approved(user: User, *, business_name: str) -> bool:
    name = _name(user)
    url = settings.public_base_url.rstrip("/")
    subject = "Compte professionnel approuvé"
    text = (
        f"Bonjour {name},\n\n"
        f"Félicitations ! Votre compte professionnel « {business_name} » a été validé.\n\n"
        "Vous bénéficiez du badge vendeur officiel, des paiements Mobile Money "
        "in-app et d'une visibilité renforcée.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("success")
        + email_badge("Approuvé", kind="success")
        + email_h1(f"Félicitations, {name} !")
        + email_p(
            f"Votre compte professionnel <strong>« {business_name} »</strong> "
            "a été validé par notre équipe."
        )
        + email_p("Vous bénéficiez désormais de :")
        + email_list([
            "Le badge <strong>vendeur officiel</strong> sur toutes vos annonces",
            "Les paiements <strong>Mobile Money</strong> directement dans l'application",
            "Une visibilité renforcée dans les résultats de recherche",
            "Le support prioritaire de l'équipe SombaTeka",
        ])
        + _cta(url + "/sell", "Publier ma première annonce")
        + email_signature()
    )
    return _send(
        user, email_type="pro", subject=subject, text=text, html_body=html,
        data={"business_name": business_name}, key=f"kyc_ok:{user.id}",
    )


def send_kyc_rejected(user: User, *, business_name: str, reason: str | None = None) -> bool:
    name = _name(user)
    url = f"{settings.public_base_url.rstrip('/')}/kyc"
    subject = "Demande de compte pro — informations requises"
    reason_txt = (reason or "").strip() or "Documents incomplets ou illisibles"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre demande de compte professionnel « {business_name} » n'a pas pu être "
        f"validée pour le moment : {reason_txt}.\n\n"
        "Vous pouvez corriger votre dossier et soumettre une nouvelle demande.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("warning")
        + email_badge("Action requise", kind="warning")
        + email_h1("Votre dossier nécessite des corrections")
        + email_p(
            f"Bonjour <strong>{name}</strong>, votre demande de compte "
            f"professionnel <strong>« {business_name} »</strong> n'a pas pu être "
            "validée pour le moment."
        )
        + email_kv([("Motif", reason_txt)])
        + email_callout(
            "Vous pouvez corriger votre dossier et soumettre une nouvelle "
            "demande — l'équipe réexaminera votre candidature.",
        )
        + _cta(url, "Corriger mon dossier")
        + email_signature()
    )
    return _send(
        user, email_type="pro", subject=subject, text=text, html_body=html,
        data={"business_name": business_name, "reason": reason_txt},
        key=f"kyc_ko:{user.id}",
    )


# ---------------------------------------------------------------------------
# Annonces
# ---------------------------------------------------------------------------

def send_listing_published(user: User, listing: Listing) -> bool:
    name = _name(user)
    url = _listing_url(listing)
    price = _fmt_cdf(listing.price_cdf)
    subject = f"Annonce publiée — {listing.title}"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre annonce « {listing.title} » ({price}) est maintenant en ligne "
        "et visible par tous les acheteurs.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("success")
        + email_badge("En ligne", kind="success")
        + email_h1("Votre annonce est en ligne")
        + email_p(f"Bonjour <strong>{name}</strong>, votre annonce est "
                  "maintenant visible par tous les acheteurs :")
        + email_kv([
            ("Annonce", listing.title),
            ("Prix", price),
            ("Ville", listing.city),
        ])
        + email_callout(
            "Astuce : les annonces avec de <strong>belles photos</strong> et une "
            "description détaillée se vendent beaucoup plus vite.",
        )
        + _cta(url, "Voir mon annonce")
        + email_signature()
    )
    return _send(
        user, email_type="pro", subject=subject, text=text, html_body=html,
        data={"listing_id": listing.id, "title": listing.title},
        key=f"listing:{listing.id}",
    )


def send_price_drop(user: User, listing: Listing, *, old_price: int, new_price: int) -> bool:
    """Baisse de prix sur une annonce en favoris."""
    name = _name(user)
    url = _listing_url(listing)
    subject = f"Baisse de prix — {listing.title}"
    text = (
        f"Bonjour {name},\n\n"
        f"Le prix de « {listing.title} » (dans vos favoris) vient de baisser : "
        f"{_fmt_cdf(old_price)} → {_fmt_cdf(new_price)}.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_badge("Baisse de prix", kind="success")
        + email_h1("Une annonce de vos favoris a baissé")
        + email_p(
            f"Bonjour <strong>{name}</strong>, le prix de "
            f"«&nbsp;{listing.title}&nbsp;» — que vous suivez en favoris — "
            "vient de baisser :"
        )
        + email_kv([
            ("Annonce", listing.title),
            ("Ancien prix", _fmt_cdf(old_price)),
            ("Nouveau prix", _fmt_cdf(new_price)),
        ])
        + email_callout(
            "Les bonnes affaires partent vite — contactez le vendeur tant que "
            "l'article est disponible.",
            kind="warning",
        )
        + _cta(url, "Voir l'annonce")
        + email_signature()
    )
    return _send(
        user, email_type="digest", subject=subject, text=text, html_body=html,
        data={"listing_id": listing.id, "old": old_price, "new": new_price},
        key=f"pricedrop:{listing.id}:{user.id}:{new_price}",
        require_verified=True,
    )


# ---------------------------------------------------------------------------
# Remise / code de rendez-vous
# ---------------------------------------------------------------------------

def send_handover_code(order: Order, listing: Listing, buyer: User) -> bool:
    """Code de remise envoyé à l'acheteur — à présenter au vendeur lors de
    la réception (façon code retrait des marketplaces)."""
    name, ref = _name(buyer), _order_ref(order)
    code = order.handover_code or ""
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Votre code de remise — commande {ref}"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre code de remise pour la commande {ref} (« {listing.title} ») : "
        f"{code}\n\n"
        "Présentez-le au vendeur UNIQUEMENT lorsque vous avez reçu et vérifié "
        "l'article — il confirme la remise et déclenche le versement.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_h1(f"Code de remise — {ref}")
        + email_p(
            f"Bonjour <strong>{name}</strong>, voici votre code de remise pour "
            f"«&nbsp;{listing.title}&nbsp;» :"
        )
        + email_code(code)
        + email_callout(
            "<strong>Important :</strong> ne communiquez ce code au vendeur que "
            "lorsque vous avez reçu et vérifié l'article — il confirme la remise "
            "et déclenche le versement des fonds.",
            kind="warning",
        )
        + _cta(url, "Voir ma commande")
        + email_signature()
    )
    return _send(
        buyer, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "code": code},
        key=f"handover:{order.id}:{code}",
    )


# ---------------------------------------------------------------------------
# Rappel paiement en attente
# ---------------------------------------------------------------------------

def send_payment_pending_reminder(order: Order, listing: Listing, buyer: User) -> bool:
    """Rappel : commande créée mais jamais payée — l'article peut partir."""
    name, ref = _name(buyer), _order_ref(order)
    amount = _fmt_cdf(order.amount_cdf)
    url = f"{settings.public_base_url.rstrip('/')}/orders"
    subject = f"Finalisez votre commande {ref}"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre commande {ref} pour « {listing.title} » ({amount}) attend "
        "toujours votre paiement.\n\n"
        "L'article reste disponible tant qu'aucune autre commande n'est payée — "
        "ne le laissez pas passer.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_badge("Paiement en attente", kind="warning")
        + email_h1(f"Finalisez votre commande {ref}")
        + email_p(
            f"Bonjour <strong>{name}</strong>, votre commande "
            f"<strong>{ref}</strong> attend toujours votre paiement :"
        )
        + email_kv([
            ("Article", listing.title),
            ("Montant", amount),
            ("Statut", "En attente de paiement"),
        ])
        + email_callout(
            "L'article reste disponible tant qu'aucune autre commande n'est "
            "payée — ne le laissez pas passer.",
            kind="warning",
        )
        + _cta(url, "Payer maintenant")
        + email_signature()
    )
    return _send(
        buyer, email_type="order", subject=subject, text=text, html_body=html,
        data={"order_ref": ref, "title": listing.title, "amount": order.amount_cdf},
        key=f"pay_remind:{order.id}",
    )


# ---------------------------------------------------------------------------
# Modération du compte
# ---------------------------------------------------------------------------

def send_account_banned(user: User, *, reason: str | None = None) -> bool:
    name = _name(user)
    support = "support@sombatekaonline.com"
    url = settings.public_base_url.rstrip("/")
    subject = "Votre compte SombaTeka a été suspendu"
    reason_txt = (reason or "").strip() or "Non respect de nos conditions d'utilisation"
    text = (
        f"Bonjour {name},\n\n"
        f"Votre compte SombaTeka a été suspendu : {reason_txt}.\n\n"
        f"Pour contester ou obtenir plus d'informations : {support}.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("danger")
        + email_badge("Compte suspendu", kind="danger")
        + email_h1("Votre compte a été suspendu")
        + email_p(
            f"Bonjour <strong>{name}</strong>, votre compte SombaTeka a été "
            "suspendu par notre équipe de modération."
        )
        + email_kv([("Motif", reason_txt)])
        + email_callout(
            "Pour contester cette décision ou obtenir plus d'informations, "
            "répondez à cet e-mail ou écrivez à "
            f"<a href='mailto:{support}' style='color:#2563eb'>{support}</a>.",
            kind="warning",
        )
        + email_signature()
    )
    return _send(
        user, email_type="moderation", subject=subject, text=text, html_body=html,
        data={"reason": reason_txt}, key=f"ban:{user.id}",
    )


def send_account_unbanned(user: User) -> bool:
    name = _name(user)
    url = settings.public_base_url.rstrip("/")
    subject = "Votre compte SombaTeka est rétabli"
    text = (
        f"Bonjour {name},\n\n"
        "Bonne nouvelle : votre compte SombaTeka est de nouveau actif. "
        "Vous pouvez reprendre vos achats et ventes normalement.\n\n"
        f"— SombaTeka\n{url}"
    )
    html = (
        email_status_icon("success")
        + email_badge("Compte rétabli", kind="success")
        + email_h1("Votre compte est rétabli")
        + email_p(
            f"Bonjour <strong>{name}</strong>, bonne nouvelle : votre compte "
            "SombaTeka est de nouveau actif."
        )
        + email_p("Vous pouvez reprendre vos achats et ventes normalement.")
        + _cta(url, "Retourner sur SombaTeka")
        + email_signature()
    )
    return _send(
        user, email_type="moderation", subject=subject, text=text, html_body=html,
        data={}, key=f"unban:{user.id}",
    )


# ---------------------------------------------------------------------------
# Support — accusé de réception
# ---------------------------------------------------------------------------

def send_support_received(email: str, *, thread_id: int, subject_clean: str) -> bool:
    """Accusé de réception automatique quand un client écrit à support@..."""
    url = settings.public_base_url.rstrip("/")
    subject = f"Nous avons bien reçu votre message [SombaTeka #{thread_id}]"
    text = (
        "Bonjour,\n\n"
        f"Nous confirmons la réception de votre demande « {subject_clean} ».\n\n"
        "Un membre de notre équipe vous répondra sous 24 heures ouvrées. "
        "Répondez directement à cet e-mail pour ajouter des informations.\n\n"
        f"— Support SombaTeka\n{url}"
    )
    html = (
        email_status_icon("info")
        + email_h1("Demande bien reçue")
        + email_p(
            "Bonjour, nous confirmons la réception de votre demande "
            f"«&nbsp;<strong>{subject_clean}</strong>&nbsp;»."
        )
        + email_kv([
            ("Numéro de ticket", f"#{thread_id}"),
            ("Délai de réponse", "24 h ouvrées"),
        ])
        + email_callout(
            "Répondez directement à cet e-mail pour ajouter des informations "
            "ou des pièces jointes à votre demande.",
        )
        + email_signature()
    )
    try:
        return send_email_async(
            email,
            subject,
            text,
            html_body=_html_wrapper(subject, html, preheader=subject),
            email_type="support",
            idempotency_key=f"sombateka:support-ack:{thread_id}",
            reply_to="support@sombatekaonline.com",
        )
    except Exception:
        logger.exception("support ack email failed (thread %s)", thread_id)
        return False
