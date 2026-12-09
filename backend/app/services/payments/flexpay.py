from __future__ import annotations

import logging
import uuid

import httpx

from app.services.payments.provider import PaymentInitResult, PaymentProvider
from app.settings import settings

logger = logging.getLogger(__name__)

# FlexPay — agrégateur 100% congolais : M-Pesa, Airtel Money, Orange Money,
# Africell + cartes Visa/Mastercard. USSD push direct sur le téléphone client.
# Doc : https://flexpay.cd — endpoints corporate v1.
_TX_MOBILE_MONEY = "1"
_TX_CARD = "2"

# Statuts transaction FlexPay (endpoint /check)
_STATUS_SUCCESS = "0"
_STATUS_PENDING = "2"
_STATUS_FAILED = "1"


class FlexPayProvider(PaymentProvider):
    name = "flexpay"

    def _base_urls(self) -> tuple[str, str]:
        payment = (settings.flexpay_payment_url or "").rstrip("/")
        check = (settings.flexpay_check_url or "").rstrip("/")
        return payment, check

    async def initiate_collection(
        self,
        *,
        amount_cdf: int,
        payer_phone: str,
        external_id: str,
        description: str,
        transaction_type: str = _TX_MOBILE_MONEY,
    ) -> PaymentInitResult:
        if not settings.flexpay_merchant_code or settings.payment_sandbox_mode:
            ref = f"FP-SBX-{uuid.uuid4().hex[:12].upper()}"
            return PaymentInitResult(
                provider_reference=ref,
                ussd_code="Push USSD sur votre téléphone puis valider le PIN (sandbox)",
                raw={"sandbox": True, "external_id": external_id},
            )

        payment_url, _ = self._base_urls()
        headers = {
            "Authorization": f"Bearer {settings.flexpay_api_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "merchantCode": settings.flexpay_merchant_code,
            "transactionType": transaction_type,
            "reference": external_id,
            "phoneNumber": payer_phone.lstrip("+"),
            "amount": str(amount_cdf),
            "currency": "CDF",
            "callbackUrl": settings.flexpay_callback_url,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                f"{payment_url}/paymentService", json=payload, headers=headers
            )
            r.raise_for_status()
            data = r.json()

        code = str(data.get("code", ""))
        if code != "0":
            raise RuntimeError(
                f"FlexPay a refusé l'initiation : {data.get('message', 'erreur inconnue')}"
            )
        # transactionType=2 (carte) : FlexPay renvoie une URL de page hébergée
        checkout_url = data.get("url") or data.get("payUrl") or data.get("redirectUrl")
        return PaymentInitResult(
            provider_reference=str(data.get("orderNumber") or external_id),
            checkout_url=checkout_url,
            ussd_code=None
            if checkout_url
            else "Confirmez le paiement avec votre code PIN Mobile Money",
            raw=data,
        )

    async def check_status(self, order_number: str) -> str | None:
        """Interroge l'API FlexPay /check — retourne '0' succès, '1' échec, '2' en attente."""
        _, check_url = self._base_urls()
        if not check_url:
            return None
        headers = {"Authorization": f"Bearer {settings.flexpay_api_token}"}
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                r = await client.get(f"{check_url}/check/{order_number}", headers=headers)
                r.raise_for_status()
                data = r.json()
        except Exception:
            logger.exception("flexpay check failed order=%s", order_number)
            return None
        tx = data.get("transaction") or {}
        return str(tx.get("status") or "")

    def verify_webhook_signature(self, body: bytes, signature: str | None) -> bool:
        # FlexPay n'envoie pas de signature HMAC : la vérification réelle se
        # fait côté endpoint en rappelant l'API /check (verify callback).
        return True


async def verify_flexpay_transaction(provider: FlexPayProvider, order_number: str) -> bool | None:
    """Vérifie le statut réel auprès de FlexPay — None si indéterminé."""
    status = await provider.check_status(order_number)
    if status == _STATUS_SUCCESS:
        return True
    if status == _STATUS_FAILED:
        return False
    if status == _STATUS_PENDING:
        return None
    return None
