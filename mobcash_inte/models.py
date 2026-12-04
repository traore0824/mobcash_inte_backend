import uuid

from django.db import models
from django.db.models import Q

from accounts.models import AppName, TelegramUser, User
import constant
from crypto_fields import encrypt, decrypt


# ---------------------------------------------------------------------------
# Crypto: last known price cache (fallback when CoinGecko is unavailable)
# ---------------------------------------------------------------------------

class LastPrice(models.Model):
    crypto_id = models.CharField(max_length=150)
    price = models.DecimalField(max_digits=15, decimal_places=6)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Last Price"
        verbose_name_plural = "Last Prices"

    def __str__(self):
        return f"{self.crypto_id} – {self.price}"


def get_price_in_xof(crypto_id: str) -> dict:
    """Fetch the USD price from CoinGecko and cache it in LastPrice."""
    import requests

    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {"ids": crypto_id, "vs_currencies": "usd"}
    price = 0
    try:
        response = requests.get(url, params=params, timeout=10)
        try:
            price = response.json().get(crypto_id, {}).get("usd", 0)
            last_price = LastPrice.objects.filter(crypto_id=crypto_id).first()
            if not last_price:
                LastPrice.objects.create(crypto_id=crypto_id, price=price)
            else:
                last_price.price = round(price, 6)
                last_price.save()
        except Exception:
            last_price = LastPrice.objects.filter(crypto_id=crypto_id).first()
            if last_price:
                price = last_price.price
        return {"data": price or 0.00, "code": constant.CODE_SUCCESS}
    except requests.exceptions.RequestException:
        last_price = LastPrice.objects.filter(crypto_id=crypto_id).first()
        price = last_price.price if last_price else 0
        return {"data": price or 0.00, "code": constant.CODE_SUCCESS}


def get_dollar_price(dollar_marge: float) -> float:
    """Return USD→XOF rate with an added margin percentage."""
    import requests

    key = "5eee96e8f7715f937a82a2849a5636b638d7"
    url = f"https://currencyapi.net/api/v1/rates?key={key}&base=USD&output=json"
    headers = {"Accept": "application/json"}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        rate_xof = data.get("rates", {}).get("XOF")
        if rate_xof is None:
            raise ValueError("XOF rate not found")
        return round(float(rate_xof) * (1 + float(dollar_marge) / 100), 2)
    except Exception as e:
        print(f"Error fetching USD→XOF rate: {e}")
        return None


# ---------------------------------------------------------------------------
# Cryptocurrency
# ---------------------------------------------------------------------------

class Cryptocurrency(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    logo = models.URLField(blank=True, null=True)
    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=250, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    symbol = models.CharField(max_length=100, blank=True, null=True)
    sale_adress = models.TextField(blank=True, null=True)
    fee = models.DecimalField(max_digits=4, decimal_places=2, blank=True, null=True)
    minimun_buy = models.PositiveIntegerField(blank=True, null=True)
    max_buy = models.PositiveIntegerField(blank=True, null=True)
    minimun_sale = models.PositiveIntegerField(blank=True, null=True)
    max_sale = models.PositiveIntegerField(blank=True, null=True)
    sale_dollar_marge = models.DecimalField(max_digits=4, decimal_places=2, default=0.5)
    buy_dollar_marge = models.DecimalField(max_digits=4, decimal_places=2, default=0.5)
    active_for_sale = models.BooleanField(default=True)
    active_for_buy = models.BooleanField(default=True)
    # V2: fixed admin-defined prices (no CoinGecko margin calculation)
    buy_price = models.PositiveIntegerField(blank=True, null=True, help_text="Prix fixe d'achat par unité en FCFA (V2)")
    sale_price = models.PositiveIntegerField(blank=True, null=True, help_text="Prix fixe de vente par unité en FCFA (V2)")

    class Meta:
        verbose_name = "Cryptocurrency"
        verbose_name_plural = "Cryptocurrencies"

    def public_amount(self, type_trans: str):
        """Return the public price (XOF) including margin."""
        response = get_price_in_xof(crypto_id=self.code.lower())
        if response.get("code") != constant.CODE_EXEPTION:
            coingecko_amount = response.get("data")
            dollar_price = get_dollar_price(
                self.sale_dollar_marge if type_trans == "sale" else self.buy_dollar_marge
            )
            if dollar_price:
                return int(float(coingecko_amount) * float(dollar_price))
        return self.amount

    def __str__(self):
        return self.name or self.code


# ---------------------------------------------------------------------------
# CryptoNetwork – blockchain network/address linked to a Cryptocurrency
# (e.g. TRC20, ERC20, BEP20 for USDT)
# ---------------------------------------------------------------------------

class CryptoNetwork(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    name = models.CharField(max_length=100)
    symbol = models.CharField(max_length=50, blank=True, null=True)
    logo = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    fee = models.DecimalField(max_digits=10, decimal_places=4, blank=True, null=True)
    crypto = models.ForeignKey(
        Cryptocurrency, on_delete=models.CASCADE, related_name="networks", blank=True, null=True
    )

    class Meta:
        verbose_name = "Crypto Network"
        verbose_name_plural = "Crypto Networks"

    def __str__(self):
        return f"{self.name} ({self.symbol})"


class UploadFile(models.Model):
    file = models.FileField(upload_to="media", blank=True, null=True)

    class Meta:
        verbose_name = "Upload File"
        verbose_name_plural = "Upload Files"

    def __str__(self):
        return str(self.id)

    class Meta:
        verbose_name = "championnat"
        verbose_name_plural = "championnats"


class Advertisement(models.Model):
    image = models.TextField(blank=True, null=True)
    # content = models.TextField()
    enable = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Advertisement"
        verbose_name_plural = "Advertisements"

    def __str__(self):
        return str(self.id)


class Caisse(models.Model):
    solde = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    updated_at = models.DateTimeField(blank=True, null=True)
    bet_app = models.ForeignKey(AppName, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Solde"
        verbose_name_plural = "Soldes"


class UserLimite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    updated_date = models.DateTimeField(auto_now_add=True)
    amount = models.PositiveBigIntegerField(default=0)


class Deposit(models.Model):
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    bet_app = models.ForeignKey(AppName, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Deposit"
        verbose_name_plural = "Deposits"

    def __str__(self):
        return str(self.id)


class IDLink(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    telegram_user = models.ForeignKey(
        TelegramUser, models.CASCADE, blank=True, null=True
    )
    user_app_id = models.CharField(max_length=120)
    app_name = models.ForeignKey(
        AppName, on_delete=models.CASCADE, blank=True, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name = "ID Link"
        verbose_name_plural = "ID Links"


class Notification(models.Model):
    reference = models.CharField(max_length=150, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    title = models.CharField(max_length=100, blank=True, null=True)

    def total_unread_notification(self, user):
        return Notification.objects.filter(user=user, is_read=False).count()


NETWORK_CHOICES = [
    ("mtn", "MTN"),
    ("moov", "MOOV"),
    ("card", "Cart"),
    ("sbin", "Celtis"),
    ("orange", "Orange"),
    ("wave", "wave"),
    ("togocom", "Togocom"),
    ("airtel", "Airtel"),
    ("mpesa", "Mpsesa"),
    ("afrimoney", "Afrimoney"),
]
API_CHOICES = [
    ("connect", "Blaffa Connect"),
    ("feexpay", "feexpay"),
    ("autopayer", "AutoPayer"),
]


class Network(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    name = models.CharField(
        max_length=100, blank=True, null=True, choices=NETWORK_CHOICES
    )
    customer_pay_fee = models.BooleanField(default=True)
    placeholder = models.CharField(blank=True, null=True, max_length=100)
    public_name = models.CharField(max_length=100, blank=True, null=True, unique=True)
    country_code = models.CharField(max_length=100, blank=True, null=True)
    indication = models.CharField(max_length=100, blank=True, null=True)
    image = models.TextField(blank=True, null=True)
    withdrawal_message = models.TextField( blank=True, null=True)
    deposit_api = models.CharField(
        max_length=100, choices=API_CHOICES, default="connect"
    )
    withdrawal_api = models.CharField(
        max_length=100, choices=API_CHOICES, default="connect"
    )
    autopayer_network_uid = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        help_text="UUID réseau AutoPayer (GET /api/aggregator/networks/). Prioritaire sur le mapping par nom.",
    )
    payment_by_link = models.BooleanField(default=False)
    payment_by_ussd_code = models.BooleanField(default=False)
    otp_required = models.BooleanField(default=False)
    deposit_message = models.TextField(blank=True, null=True)
    active_for_deposit = models.BooleanField(default=True)
    active_for_with = models.BooleanField(default=True)
    manual_processing = models.BooleanField(default=False)
    ussd_code = models.CharField(max_length=200, blank=True, null=True)
    reduce_fee = models.BooleanField(default=False)
    fee_payin = models.DecimalField(decimal_places=2, max_digits=10, blank=True, null=True)
    # Crypto payment APIs
    buy_api = models.CharField(
        max_length=100, choices=API_CHOICES, default="connect",
        help_text="API used to collect payment for crypto buy transactions"
    )
    sale_api = models.CharField(
        max_length=100, choices=API_CHOICES, default="connect",
        help_text="API used to send payout for crypto sale transactions"
    )
    # Frais par tranches (ex: Orange)
    fee_slice_enabled = models.BooleanField(default=False)
    fee_slice_threshold = models.PositiveIntegerField(blank=True, null=True, help_text="Seuil de changement de tranche (ex: 50000)")
    fee_slice_low_percent = models.DecimalField(decimal_places=2, max_digits=5, blank=True, null=True, help_text="% pour montant <= seuil")
    fee_slice_high_percent = models.DecimalField(decimal_places=2, max_digits=5, blank=True, null=True, help_text="% pour montant > seuil")
    fee_slice_fixed = models.PositiveIntegerField(default=0, help_text="Montant fixe ajouté sur la tranche haute")
    # Exemple de capture montré au client (WhatsApp) quand on demande une preuve.
    # URL publique (même pattern que `image`).
    screenshot_example = models.TextField(
        blank=True,
        null=True,
        help_text="URL de l'exemple de capture d'écran à envoyer au client lors d'une demande de preuve.",
    )
    # Wave Business (Connect Pro + lien) vs Wave personnel (numéro marchand manuel)
    wave_business = models.BooleanField(
        default=True,
        help_text="Si True (défaut): dépôt Wave via Connect Business + lien. "
        "Si False: paiement manuel vers wave_personnel_numero.",
    )
    wave_personnel_numero = models.CharField(
        max_length=30,
        blank=True,
        null=True,
        help_text="Numéro Wave personnel/marchand affiché au client quand wave_business=False.",
    )


class Setting(models.Model):
    minimum_deposit = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_withdrawal = models.DecimalField(max_digits=10, decimal_places=2)
    bonus_percent = models.DecimalField(max_digits=4, decimal_places=2)
    reward_mini_withdrawal = models.DecimalField(
        max_digits=10, decimal_places=2, default=500.00
    )
    whatsapp_phone = models.CharField(max_length=254, blank=True, null=True)
    minimum_solde = models.DecimalField(
        max_digits=12, decimal_places=2, blank=True, null=True
    )
    referral_bonus = models.BooleanField(default=True)
    deposit_reward = models.BooleanField(default=True)
    deposit_reward_percent = models.DecimalField(
        max_digits=10, decimal_places=2, default=1.00
    )
    min_version = models.PositiveSmallIntegerField(blank=True, null=True)
    last_version = models.PositiveSmallIntegerField(blank=True, null=True)
    dowload_apk_link = models.URLField(blank=True, null=True)
    wave_default_link = models.URLField(blank=True, null=True)
    connect_pro_password = models.CharField(max_length=250, blank=True, null=True)
    connect_pro_email = models.CharField(max_length=250, blank=True, null=True)
    _connect_pro_token = models.TextField(blank=True, null=True, db_column='connect_pro_token')
    _connect_pro_refresh = models.TextField(blank=True, null=True, db_column='connect_pro_refresh')
    expired_connect_pro_token = models.DateTimeField(blank=True, null=True)

    @property
    def connect_pro_token(self):
        return decrypt(self._connect_pro_token)

    @connect_pro_token.setter
    def connect_pro_token(self, value):
        self._connect_pro_token = encrypt(value)

    @property
    def connect_pro_refresh(self):
        return decrypt(self._connect_pro_refresh)

    @connect_pro_refresh.setter
    def connect_pro_refresh(self, value):
        self._connect_pro_refresh = encrypt(value)
    orange_default_link = models.URLField(blank=True, null=True)
    mtn_default_link = models.URLField(blank=True, null=True)
    telegram = models.CharField(blank=True, null=True, max_length=500)
    moov_marchand_phone = models.CharField(max_length=250, blank=True, null=True)
    mtn_marchand_phone = models.CharField(max_length=250, blank=True, null=True)
    orange_marchand_phone = models.CharField(max_length=250, blank=True, null=True)
    connect_pro_base_url = models.URLField(blank=True, null=True)

    bf_moov_marchand_phone = models.CharField(max_length=250, blank=True, null=True)
    mobcash_api_key = models.URLField(blank=True, null=True)
    mobcash_api_secret = models.URLField(blank=True, null=True)
    bf_orange_marchand_phone = models.CharField(max_length=250, blank=True, null=True)
    requires_deposit_to_view_coupon = models.BooleanField(default=False)
    minimun_deposit_before_view_coupon = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    requires_recent_deposit_to_view_coupon = models.BooleanField(
        default=False,
        help_text="Si activé, l'utilisateur doit avoir un dépôt accepté dans les 24 dernières heures pour voir les coupons.",
    )
    max_coupons_per_day = models.PositiveIntegerField(default=10)
    max_coupons_per_week = models.PositiveIntegerField(default=50)
    enable_coupon_monetization = models.BooleanField(default=False)
    minimum_coupon_withdrawal = models.DecimalField(max_digits=10, decimal_places=2, default=1000.00)
    monetization_amount = models.DecimalField(max_digits=10, decimal_places=2, default=1.00)
    coupon_rating_points = models.DecimalField(max_digits=4, decimal_places=2, default=1.0)
    payout_mode = models.CharField(max_length=20, choices=[('immediate', 'Immédiat'), ('monthly', 'Mensuel')], default='monthly')
    min_withdrawal = models.DecimalField(max_digits=10, decimal_places=2, default=10.00)
    max_withdrawal_monthly = models.DecimalField(max_digits=10, decimal_places=2, default=500.00)
    auto_approve_withdrawal = models.BooleanField(default=False)
    coupon_enable = models.BooleanField(default=False)
    allow_all_users_publish_coupons = models.BooleanField(default=False)
    # Feature toggle flags (mirrored from betpay)
    crypto_enable = models.BooleanField(default=False)
    deposit_enable = models.BooleanField(default=True)
    withdraw_enable = models.BooleanField(default=True)
    registration_enabled = models.BooleanField(
        default=True,
        verbose_name="Inscription activée",
        help_text="Si désactivé, les nouvelles inscriptions (formulaire et Google) sont refusées.",
    )
    use_whatsapp = models.BooleanField(
        default=False,
        verbose_name="Activer WhatsApp",
        help_text="Envoi / validation via l'API My Customer (ligne WhatsApp connectée requise).",
    )
    use_chatbot = models.BooleanField(
        default=False,
        verbose_name="Activer le chatbot",
        help_text="Chat in-app via My Customer (même clé openwa_token / X-API-Key que WhatsApp).",
    )
    open_whatsapp_for_support = models.BooleanField(
        default=False,
        verbose_name="Ouvrir WhatsApp pour le support",
        help_text="Si activé, le bouton/support contact ouvre WhatsApp au lieu du chatbot.",
    )
    openwa_session_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="Session ID (obsolète)",
        help_text="Plus utilisé avec My Customer — la ligne WhatsApp se gère dans le dashboard My Customer.",
    )
    openwa_token = models.CharField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name="My Customer API Key",
        help_text="Clé développeur (header X-API-Key) depuis le dashboard My Customer.",
    )
    use_telegram = models.BooleanField(default=False)
    telegram_bot_username = models.CharField(max_length=150, blank=True, null=True)
    telegram_bot_token = models.CharField(max_length=500, blank=True, null=True)
    use_sms = models.BooleanField(default=False)
    # Commissions My Solde (gains estimés admin)
    deposit_commission_percent = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        help_text="Commission gagnée sur dépôt (% du montant accepté).",
    )
    withdrawal_commission_percent = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        help_text="Commission gagnée sur retrait (% du montant accepté).",
    )

    def __str__(self):
        return str(self.id)


TYPE_TRANS = [
    ("buy", "Achat Crypto"),
    ("sale", "Vente Crypto"),
    ("deposit", "Dépôt"),
    ("withdrawal", "Retrait"),
    ("disbursements", "Disbursements"),
    ("reward", "reward"),
]

TRANS_STATUS = [
    ("init_payment", "Une etape sur 2"),
    ("accept", "Accept"),
    ("error", "Erreur"),
    ("pending", "Pendind"),
    ("timeouf", "timeouf"),
    ("annuler", "Annuler"),
    ("expired", "Expiré"),
]


SOURCE_CHOICE = [("mobile", "Mobile"), ("web", "Web"), ("bot", "bot")]


class Transaction(models.Model):
    amount = models.PositiveIntegerField(blank=True, null=True)
    deposit_reward_amount = models.PositiveIntegerField(blank=True, null=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    telegram_user = models.ForeignKey(
        TelegramUser, on_delete=models.SET_NULL, null=True, blank=True
    )
    reference = models.CharField(max_length=255, blank=True, null=True)

    type_trans = models.CharField(max_length=120, choices=TYPE_TRANS)
    status = models.CharField(max_length=120, choices=TRANS_STATUS, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    validated_at = models.DateTimeField(blank=True, null=True)
    webhook_data = models.TextField(blank=True, null=True)
    wehook_receive_at = models.DateTimeField(blank=True, null=True)
    phone_number = models.CharField(max_length=50, blank=True, null=True)
    app = models.ForeignKey(AppName, on_delete=models.CASCADE, blank=True, null=True)
    user_app_id = models.CharField(max_length=120, blank=True, null=True)
    withdriwal_code = models.CharField(max_length=50, blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    message = models.TextField(default="Transaction en cours", blank=True, null=True)
    bot_transaction = models.BooleanField(
        default=False,
        help_text="Corrigée via agent/bot (confirm-withdrawal / retry-deposit)",
    )
    transaction_link = models.TextField(blank=True, null=True)
    net_payable_amout = models.PositiveIntegerField(blank=True, null=True)
    otp_code = models.CharField(max_length=20, blank=True, null=True)
    public_id = models.CharField(max_length=250, blank=True, null=True)
    already_process = models.BooleanField(default=False)
    source = models.CharField(
        max_length=120, blank=True, null=True, choices=SOURCE_CHOICE
    )
    payout_started = models.BooleanField(default=False)
    payout_done = models.BooleanField(default=False)

    network = models.ForeignKey(
        Network, on_delete=models.CASCADE, blank=True, null=True
    )
    old_status  = models.CharField(
        max_length=120, choices=TRANS_STATUS, default="pending"
    )
    old_public_id = models.CharField(
        max_length=120, choices=TRANS_STATUS, default="pending"
    )
    success_webhook_send = models.BooleanField(default=False)
    fail_webhook_send = models.BooleanField(default=False)
    pending_webhook_send = models.BooleanField(default=False)
    timeout_webhook_send = models.BooleanField(default=False)
    api = models.CharField(max_length=100, blank=True, null=True)
    event_send= models.BooleanField(default=False)
    fond_calculate = models.BooleanField(default=False)
    all_status = models.JSONField(default=list, blank=True)
    fixed_by_admin = models.BooleanField(default=False)
    mobcash_response = models.TextField(blank=True, null=True)
    ussd_code = models.CharField(max_length=200, blank=True, null=True)
    connect_pro_response = models.TextField(blank=True, null=True)
    credit_used = models.PositiveIntegerField(default=0)
    betmomo_operation_ref = models.CharField(
        max_length=120,
        blank=True,
        null=True,
        help_text="Référence opération BetMomo (ex: BWTSP..., BWTBD...)"
    )

    # Crypto fields
    crypto = models.ForeignKey(
        Cryptocurrency, on_delete=models.SET_NULL, blank=True, null=True
    )
    wallet_link = models.CharField(max_length=120, blank=True, null=True)
    total_crypto = models.DecimalField(decimal_places=8, max_digits=18, default=0)
    hash = models.CharField(max_length=250, blank=True, null=True)
    fee = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Transaction"
        verbose_name_plural = "Transactions"
        ordering = ["-created_at"]

    def __str__(self):
        return str(self.id)

    def change_status(self, new_status, source, data=None, message=None, extra_fields=None):
        """
        Change le statut de la transaction ET crée une entrée d'audit automatiquement.
        Remplace le pattern : transaction.status = "xxx" + track_status_change() + save()
        """
        import json
        from django.utils import timezone as tz

        old_status = self.status
        self.status = new_status
        fields_to_update = ["status"]

        if message:
            self.message = message
            fields_to_update.append("message")

        if source in [
            TransactionStatusHistory.Source.EXCEPTION,
            TransactionStatusHistory.Source.API_ERROR,
            TransactionStatusHistory.Source.WEBHOOK_ERROR,
        ] and data:
            self.error_message = str(data)[:1000]
            fields_to_update.append("error_message")

        if extra_fields:
            fields_to_update.extend(extra_fields)

        self.save(update_fields=list(set(fields_to_update)))

        # Mise à jour all_status (compatibilité avec l'existant)
        if not isinstance(self.all_status, list):
            self.all_status = []
        temp = list(self.all_status)
        temp.append({"status": new_status, "timestamp": tz.now().isoformat(), "source": source})
        self.all_status = temp
        self.save(update_fields=["all_status"])

        # JSONField strict : éviter rollback si data contient Decimal/datetime/objets
        if isinstance(data, (dict, list)):
            try:
                trigger_data = json.loads(json.dumps(data, default=str))
            except Exception:
                trigger_data = {"raw_info": str(data)[:2000]}
        elif data:
            trigger_data = {"raw_info": str(data)[:2000]}
        else:
            trigger_data = {}

        TransactionStatusHistory.objects.create(
            transaction=self,
            old_status=old_status,
            new_status=new_status,
            trigger_source=source,
            trigger_data=trigger_data,
            message=message or f"Status changed from {old_status} to {new_status} via {source}",
        )


class CaisseBalanceSnapshot(models.Model):
    """
    Historique du solde d'une AppName après une transaction réussie.
    Écrit en Celery (async) pour ne pas bloquer le flux de paiement.
    """

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    bet_app = models.ForeignKey(
        AppName,
        on_delete=models.CASCADE,
        related_name="balance_snapshots",
    )
    solde = models.DecimalField(max_digits=14, decimal_places=2)
    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="balance_snapshots",
    )
    type_trans = models.CharField(max_length=120, blank=True, null=True)
    amount = models.PositiveIntegerField(blank=True, null=True)
    network_name = models.CharField(max_length=100, blank=True, null=True)
    reference = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        verbose_name = "Snapshot solde caisse"
        verbose_name_plural = "Snapshots solde caisse"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["bet_app", "-created_at"]),
        ]

    def __str__(self):
        app = getattr(self.bet_app, "name", self.bet_app_id)
        return f"{app} @ {self.created_at}: {self.solde}"


class TransactionStatusHistory(models.Model):
    class Source(models.TextChoices):
        WEBHOOK       = "WEBHOOK",       "Webhook"
        API_RESPONSE  = "API_RESPONSE",  "Réponse API"
        EXCEPTION     = "EXCEPTION",     "Exception/Erreur Technique"
        ADMIN         = "ADMIN",         "Action Admin"
        SYSTEM        = "SYSTEM",        "Système"
        WEBHOOK_ERROR = "WEBHOOK_ERROR", "Erreur Webhook"
        API_ERROR     = "API_ERROR",     "Erreur API"
        USER          = "USER",          "Action Utilisateur"
        AGENT_BOT     = "AGENT_BOT",     "Corrigé via agent/bot"

    transaction    = models.ForeignKey(Transaction, on_delete=models.CASCADE, related_name="status_history")
    old_status     = models.CharField(max_length=120)
    new_status     = models.CharField(max_length=120)
    trigger_source = models.CharField(max_length=50, choices=Source.choices)
    trigger_data   = models.JSONField(default=dict, blank=True)
    message        = models.TextField(blank=True, null=True)
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Historique Statut Transaction"
        verbose_name_plural = "Historiques Statuts Transactions"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.transaction_id} | {self.old_status} → {self.new_status} ({self.trigger_source})"


class Bonus(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE, blank=True, null=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    reason_bonus = models.CharField(max_length=255)
    bonus_with = models.BooleanField(default=False)
    bonus_delete = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Bonus"
        verbose_name_plural = "Bonuss"


class Reward(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def referral_code(self):
        return self.user.referral_code

    def share_link(self):
        return f"Utilisez le code {self.user.referral_code} pour bénéficier d'avantages exclusifs sur Coobet. Effectuez vos dépôts et retraits 1xbet de façon instantanée et bénéficiez de 2'%' sur chaque dépôt effectué par votre filiale. Téléchargez l'application maintenant et partagez le plaisir avec vos proches ! 📲 Lien pour télécharger l'application :\n 👉 {Setting.objects.first().dowload_apk_link}"

    def __str__(self):
        return str(self.id)

    class Meta:
        verbose_name = "Recompense"
        verbose_name_plural = "Recompenses"


class BotMessage(models.Model):
    content = models.CharField(max_length=250)
    chat = models.CharField(max_length=100)


class UserPhone(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, models.CASCADE, blank=True, null=True)
    telegram_user = models.ForeignKey(
        TelegramUser, models.CASCADE, blank=True, null=True
    )
    phone = models.CharField(max_length=120)
    network = models.ForeignKey(
        Network, on_delete=models.CASCADE, blank=True, null=True
    )


class CancellationDebtBlacklist(models.Model):
    """
    Liste noire dette après annulation Connect (transaction_request_cancel).
    Matching large: user, phones et IDLink / user_app_id.
    Reste active à vie tant qu'un admin ne supprime pas l'entrée.
    """

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    debt_amount = models.PositiveIntegerField(default=0)
    user_ids = models.JSONField(default=list, blank=True)
    phones = models.JSONField(default=list, blank=True)
    bet_app_ids = models.JSONField(default=list, blank=True)
    cancelled_references = models.JSONField(default=list, blank=True)
    last_message = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Liste noire dette annulation"
        verbose_name_plural = "Listes noires dette annulation"
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Debt {self.debt_amount} FCFA ({self.id})"


class CancellationDebtEvent(models.Model):
    EVENT_CHOICES = [
        ("cancel_add", "Annulation (+dette)"),
        ("deposit_block", "Dépôt bloqué (-dette)"),
        ("withdrawal_block", "Retrait bloqué (-dette)"),
    ]

    created_at = models.DateTimeField(auto_now_add=True)
    blacklist = models.ForeignKey(
        CancellationDebtBlacklist,
        on_delete=models.CASCADE,
        related_name="events",
    )
    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cancellation_debt_events",
    )
    event_type = models.CharField(max_length=40, choices=EVENT_CHOICES)
    amount = models.PositiveIntegerField(default=0)
    reference = models.CharField(max_length=255, blank=True, null=True)
    message = models.TextField(blank=True, null=True)
    webhook_data = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Événement dette annulation"
        verbose_name_plural = "Événements dette annulation"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.event_type} {self.amount} ({self.reference})"


class WebhookLog(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        PROCESSING = "processing", "En cours"
        SUCCESS = "success", "Succès"
        FAILED = "failed", "Échec"

    created_at = models.DateTimeField(auto_now_add=True)
    webhook_data = models.JSONField(default=dict)
    api = models.CharField(max_length=100)
    reference = models.CharField(max_length=255, blank=True, null=True)
    header = models.TextField(blank=True, null=True)

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)
    processed = models.BooleanField(default=False)


class Coupon(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    bet_app = models.ForeignKey(
        AppName, on_delete=models.CASCADE, blank=True, null=True
    )
    code = models.CharField(max_length=150, blank=True, null=True)

    def __str__(self):
        return str(self.id)


class TestModel(models.Model):
    name = models.TextField(blank=True, null=True)

    def __str__(self):
        return str(self.name)

    class Meta:
        verbose_name = "Test Model"
        verbose_name_plural = "Test Models"


PAYMENT_METHOD_CHOICES = [
    ("MOBILE_MONEY", "Mobile Money"),
    ("BANK_TRANSFER", "Bank Transfer"),
    ("OTHER", "Other"),
]


PARTNER_TRANS_STATUS = [
    ("pending", "Pending"),
    ("accept", "Accept"),
    ("failed", "Failed"),
    ("annuler", "Annulé"),
]

PARTNER_TRANS_TYPE = [
    ("deposit", "Dépôt"),
    ("withdrawal", "Retrait"),
]


class PartnerTransaction(models.Model):
    partner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="partner_transactions")
    app = models.ForeignKey(AppName, on_delete=models.CASCADE)
    network = models.ForeignKey(Network, on_delete=models.SET_NULL, blank=True, null=True)
    reference = models.CharField(max_length=255, unique=True)
    external_reference = models.CharField(max_length=255, blank=True, null=True)
    type_trans = models.CharField(max_length=50, choices=PARTNER_TRANS_TYPE)
    status = models.CharField(max_length=50, choices=PARTNER_TRANS_STATUS, default="pending")
    amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    user_app_id = models.CharField(max_length=120)
    withdriwal_code = models.CharField(max_length=50, blank=True, null=True)
    bet_response = models.TextField(blank=True, null=True)
    event_send = models.BooleanField(default=False)
    mobcash_api_is_call = models.BooleanField(default=False)
    last_xbet_trans = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    validated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name = "Partner Transaction"
        verbose_name_plural = "Partner Transactions"
        ordering = ["-created_at"]

    def __str__(self):
        return self.reference


class RechargeMobcashBalance(models.Model):
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(
        max_length=50, choices=PAYMENT_METHOD_CHOICES, default="MOBILE_MONEY"
    )
    payment_reference = models.CharField(max_length=255)
    notes = models.TextField(blank=True, null=True, default="Aucune note n'a ete enregistrer")
    payment_proof = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        verbose_name = "Recharge Mobcash Balance"
        verbose_name_plural = "Recharge Mobcash Balances"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Recharge {self.payment_reference} - {self.amount}"


class UserCredit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='credit')
    amount = models.PositiveIntegerField(default=0)
    note = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Crédit utilisateur"
        verbose_name_plural = "Crédits utilisateurs"

    def __str__(self):
        return f"UserCredit({self.user}, {self.amount} FCFA)"


class CouponV2(models.Model):
    COUPON_TYPES = [
        ('single', 'Paris simple'),
        ('combine', 'Paris combiné'),
        ('system', 'Système'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    bet_app = models.ForeignKey(AppName, on_delete=models.CASCADE, blank=True, null=True)
    code = models.CharField(max_length=150, blank=True, null=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='published_coupons_v2', blank=True, null=True)
    likes_count = models.PositiveIntegerField(default=0)
    dislikes_count = models.PositiveIntegerField(default=0)
    coupon_type = models.CharField(max_length=20, choices=COUPON_TYPES, default='combine')
    cote = models.DecimalField(max_digits=6, decimal_places=2, default=1.00)
    match_count = models.PositiveIntegerField(default=1)
    potential_gain = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Coupon V2"
        verbose_name_plural = "Coupons V2"

    def __str__(self):
        return str(self.id)


class CouponRatingV2(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    coupon = models.ForeignKey(CouponV2, on_delete=models.CASCADE, related_name='ratings')
    is_like = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'coupon']
        verbose_name = "Vote Coupon V2"
        verbose_name_plural = "Votes Coupon V2"

    def __str__(self):
        return str(self.id)


class CouponWallet(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='coupon_wallet')
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_earned = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    pending_payout = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Portefeuille Coupon"
        verbose_name_plural = "Portefeuilles Coupon"

    def __str__(self):
        return f"Wallet({self.user}, {self.balance} FCFA)"


COUPON_PAYOUT_STATUS = [
    ('pending', 'En attente'),
    ('processing', 'En cours'),
    ('completed', 'Terminé'),
    ('failed', 'Échec'),
    ('cancelled', 'Annulé'),
]

COUPON_PAYOUT_TYPE = [
    ('automatic', 'Automatique - Seuil atteint'),
    ('monthly', 'Paiement mensuel'),
    ('manual', 'Manuel admin'),
]


class CouponPayout(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    wallet = models.ForeignKey(CouponWallet, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payout_type = models.CharField(max_length=20, choices=COUPON_PAYOUT_TYPE)
    status = models.CharField(max_length=20, choices=COUPON_PAYOUT_STATUS, default='pending')
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    payment_method = models.CharField(max_length=50, default='bank_transfer')
    transaction_id = models.CharField(max_length=100, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name = "Versement Coupon"
        verbose_name_plural = "Versements Coupon"
        ordering = ['-created_at']

    def __str__(self):
        return str(self.id)


COUPON_WITHDRAWAL_STATUS = [
    ('pending', 'En attente'),
    ('approved', 'Approuvé'),
    ('rejected', 'Rejeté'),
    ('completed', 'Terminé'),
]


class CouponWithdrawal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    wallet = models.ForeignKey(CouponWallet, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=COUPON_WITHDRAWAL_STATUS, default='pending')
    bank_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)
    account_holder = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    admin_notes = models.TextField(blank=True)

    class Meta:
        verbose_name = "Retrait Coupon"
        verbose_name_plural = "Retraits Coupon"
        ordering = ['-created_at']

    def __str__(self):
        return str(self.id)


class AuthorComment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments_written')
    coupon_author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments_received')
    coupon = models.ForeignKey(CouponV2, on_delete=models.CASCADE, related_name='comments', null=True, blank=True)
    content = models.TextField()
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Commentaire Auteur"
        verbose_name_plural = "Commentaires Auteur"
        indexes = [
            models.Index(fields=['coupon_author', 'created_at']),
            models.Index(fields=['parent', 'created_at']),
        ]

    def __str__(self):
        return str(self.id)


class AuthorCouponRating(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ratings_given')
    coupon_author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ratings_received')
    coupon = models.ForeignKey(CouponV2, on_delete=models.CASCADE, related_name='author_ratings', null=True, blank=True)
    is_like = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'coupon_author']
        verbose_name = "Vote Auteur"
        verbose_name_plural = "Votes Auteur"

    def __str__(self):
        return str(self.id)


class ChatbotHumanMessage(models.Model):
    """
    Réponse d'un conseiller (My Customer) reçue via le webhook
    conversation.human_reply — servie au mobile via polling.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation_id = models.CharField(max_length=64, db_index=True)
    remote_message_id = models.CharField(max_length=64, blank=True, null=True)
    customer_external_id = models.CharField(max_length=255, blank=True, default="")
    content = models.TextField()
    media_type = models.CharField(max_length=16, blank=True, default="text")
    media_url = models.URLField(max_length=1000, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Chatbot Human Message"
        verbose_name_plural = "Chatbot Human Messages"
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["remote_message_id"],
                condition=Q(remote_message_id__isnull=False),
                name="uniq_chatbot_remote_message_id",
            ),
        ]

    def __str__(self):
        return f"{self.conversation_id} · {self.content[:40]}"



# ---------------------------------------------------------------------------
# Annulation paris (Connect → Mobcash → app Mobcash Cancel)
# ---------------------------------------------------------------------------

BETTING_CANCEL_JOB_STATUS = [
    ("pending", "En attente"),
    ("processing", "En cours"),
    ("success", "Succès"),
    ("failed", "Échec"),
]


MOBCASH_TEL_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sans 0/O ni 1/I


def normalize_platform_name(value) -> str:
    """« Winwin.bet » / « WinWin.bet » / « winwin bet » → « winwinbet »."""
    return "".join(ch for ch in str(value or "").lower() if ch.isalnum())


def generate_mobcash_tel_code() -> str:
    import secrets

    while True:
        code = "".join(secrets.choice(MOBCASH_TEL_CODE_ALPHABET) for _ in range(6))
        if not MobcashTel.objects.filter(code=code).exists():
            return code


class MobcashTel(models.Model):
    """Téléphone Mobcash Cancel lié à une app : il ne prend que les annulations de cette app."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(
        "Code Mobcash", max_length=6, unique=True, default=generate_mobcash_tel_code,
        help_text="À saisir dans l'app Mobcash Cancel après la connexion.",
    )
    app = models.ForeignKey(AppName, on_delete=models.PROTECT, related_name="mobcash_tels")
    label = models.CharField("Nom", max_length=100, blank=True, default="")
    is_active = models.BooleanField("Actif", default=True)
    last_seen_at = models.DateTimeField("Vu la dernière fois", null=True, blank=True)
    app_version = models.CharField(max_length=32, blank=True, default="")
    device_info = models.CharField(max_length=128, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Téléphone Mobcash"
        verbose_name_plural = "Téléphones Mobcash"
        ordering = ["app__name", "label"]

    def __str__(self):
        return f"{self.code} · {self.app.name}" + (f" · {self.label}" if self.label else "")


def app_for_platform(platform):
    """AppName dont le nom correspond à la plateforme envoyée par Connect (casse et ponctuation ignorées)."""
    key = normalize_platform_name(platform)
    if not key:
        return None
    for app in AppName.objects.all():
        if normalize_platform_name(app.name) == key:
            return app
    return None


class BettingCancelJob(models.Model):
    """Job d'annulation 1x/my Mobcash demandé par Connect, exécuté par l'app device."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_bet_id = models.CharField(max_length=64, db_index=True)
    reference = models.CharField(max_length=128, db_index=True)
    connect_transaction_uid = models.CharField(max_length=64, blank=True, default="", db_index=True)
    platform = models.CharField(max_length=128, blank=True, default="")
    amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    transaction_type = models.CharField(max_length=32, blank=True, default="DEPOSIT")
    reason = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=BETTING_CANCEL_JOB_STATUS, default="pending", db_index=True)
    result_message = models.TextField(blank=True, default="")
    callback_url = models.URLField(max_length=500, blank=True, default="")
    raw_request = models.JSONField(default=dict, blank=True)
    raw_result = models.JSONField(default=dict, blank=True)
    app = models.ForeignKey(
        AppName, on_delete=models.SET_NULL, null=True, blank=True, related_name="betting_cancel_jobs",
        help_text="App reconnue depuis « platform » : seuls ses téléphones prennent le job.",
    )
    mobcash_tel = models.ForeignKey(
        "MobcashTel", on_delete=models.SET_NULL, null=True, blank=True, related_name="jobs",
    )
    claimed_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Job annulation paris"
        verbose_name_plural = "Jobs annulation paris"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["reference"]),
        ]

    def __str__(self):
        return f"{self.reference} · {self.user_bet_id} · {self.status}"
