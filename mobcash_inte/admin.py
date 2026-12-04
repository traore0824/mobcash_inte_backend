from django.contrib import admin
from django import forms

from accounts.models import Advertisement
from .models import (
    AuthorComment,
    AuthorCouponRating,
    Bonus,
    Caisse,
    CaisseBalanceSnapshot,
    CancellationDebtBlacklist,
    CancellationDebtEvent,
    Coupon,
    CouponPayout,
    CouponRatingV2,
    CouponV2,
    CouponWallet,
    CouponWithdrawal,
    Cryptocurrency,
    CryptoNetwork,
    IDLink,
    LastPrice,
    Network,
    Notification,
    RechargeMobcashBalance,
    Reward,
    Setting,
    TestModel,
    Transaction,
    TransactionStatusHistory,
    UserCredit,
    UserPhone,
    WebhookLog,
)


@admin.register(Network)
class NetworkAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "public_name",
        "country_code",
        "deposit_api",
        "withdrawal_api",
        "payment_by_link",
        "wave_business",
        "otp_required",
        "active_for_deposit",
        "active_for_with",
        "customer_pay_fee",
        "manual_processing",
        "has_screenshot_example",
        "created_at",
    )
    list_filter = (
        "deposit_api",
        "withdrawal_api",
        "otp_required",
        "payment_by_link",
        "wave_business",
        "active_for_deposit",
        "active_for_with",
        "customer_pay_fee",
        "manual_processing",
        "country_code",
    )
    search_fields = (
        "name",
        "public_name",
        "country_code",
        "placeholder",
        "indication",
    )
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "name",
                    "public_name",
                    "country_code",
                    "placeholder",
                    "indication",
                    "image",
                    "deposit_message",
                    "withdrawal_message",
                    "screenshot_example",
                )
            },
        ),
        (
            "APIs & Options",
            {
                "fields": (
                    "deposit_api",
                    "withdrawal_api",
                    "buy_api",
                    "sale_api",
                    "autopayer_network_uid",
                    "payment_by_link",
                    "payment_by_ussd_code",
                    "otp_required",
                    "reduce_fee",
                    "ussd_code",
                    "fee_payin",
                    "customer_pay_fee",
                    "manual_processing",
                )
            },
        ),
        (
            "Wave",
            {
                "fields": (
                    "wave_business",
                    "wave_personnel_numero",
                ),
                "description": "Wave Business = lien Connect. Sinon numéro personnel affiché au client.",
            },
        ),
        (
            "Frais par tranches",
            {
                "fields": (
                    "fee_slice_enabled",
                    "fee_slice_threshold",
                    "fee_slice_low_percent",
                    "fee_slice_high_percent",
                    "fee_slice_fixed",
                ),
                "classes": ("collapse",),
                "description": "Activer pour des frais variables selon le montant (ex: Orange). Désactive automatiquement reduce_fee.",
            },
        ),
        (
            "Activation",
            {
                "fields": (
                    
                    "active_for_deposit",
                    "active_for_with",
                )
            },
        ),
        (
            "Metadata",
            {
                "fields": ("created_at",),
            },
        ),
    )


    @admin.display(boolean=True, description="Exemple capture")
    def has_screenshot_example(self, obj):
        return bool(obj.screenshot_example)


@admin.register(UserPhone)
class UserPhoneAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "phone",
        "user_display",
        "telegram_user_display",
        "network",
        "created_at",
    )
    list_filter = (
        "network",
        "created_at",
    )
    search_fields = (
        "phone",
        "user__email",
        "user__first_name",
        "user__last_name",
        "telegram_user__telegram_user_id",
        "telegram_user__first_name",
        "telegram_user__last_name",
    )
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)

    def user_display(self, obj):
        if not obj.user:
            return f"{obj.telegram_user.first_name} {obj.telegram_user.last_name} ({obj.telegram_user.email})"
        return f"{obj.user.first_name} {obj.user.last_name} ({obj.user.email})"

    user_display.short_description = "User"

    def telegram_user_display(self, obj):
        if obj.telegram_user:
            return (
                f"{obj.telegram_user.fullname} ({obj.telegram_user.telegram_user_id})"
            )
        return "—"

    telegram_user_display.short_description = "Telegram User"


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "is_read", "created_at", "reference")
    list_filter = ("is_read", "created_at")
    search_fields = ("title", "content", "reference", "user__email", "user__phone")
    ordering = ("-created_at",)
    autocomplete_fields = ("user",)
    readonly_fields = ("created_at",)

    fieldsets = (
        (None, {"fields": ("user", "title", "content", "reference", "is_read")}),
        (
            "Metadata",
            {
                "fields": ("created_at",),
            },
        ),
    )


class SettingAdminForm(forms.ModelForm):
    connect_pro_token = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 2}), label="Connect Pro Token"
    )
    connect_pro_refresh = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 2}), label="Connect Pro Refresh"
    )

    class Meta:
        model = Setting
        exclude = ["_connect_pro_token", "_connect_pro_refresh"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["connect_pro_token"].initial = self.instance.connect_pro_token
            self.fields["connect_pro_refresh"].initial = self.instance.connect_pro_refresh

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.connect_pro_token = self.cleaned_data.get("connect_pro_token") or ""
        instance.connect_pro_refresh = self.cleaned_data.get("connect_pro_refresh") or ""
        if commit:
            instance.save()
        return instance


@admin.register(Setting)
class SettingAdmin(admin.ModelAdmin):
    form = SettingAdminForm
    list_display = (
        "id",
        "minimum_deposit",
        "minimum_withdrawal",
        "bonus_percent",
        "referral_bonus",
        "deposit_reward",
        "deposit_reward_percent",
        "min_version",
        "moov_marchand_phone",
        "coupon_enable",
        "enable_coupon_monetization",
        "crypto_enable",
        "deposit_enable",
        "withdraw_enable",
        "registration_enabled",
        "use_whatsapp",
        "use_chatbot",
        "open_whatsapp_for_support",
        "use_telegram",
        "use_sms",
    )

    search_fields = (
        "whatsapp_phone",
        "connect_pro_email",
        "openwa_token",
        "telegram_bot_username",
    )
    list_filter = (
        "referral_bonus",
        "deposit_reward",
        "coupon_enable",
        "enable_coupon_monetization",
        "auto_approve_withdrawal",
        "use_whatsapp",
        "use_chatbot",
        "open_whatsapp_for_support",
        "use_telegram",
        "use_sms",
    )
    readonly_fields = ("id",)
    fieldsets = (
        (
            "Montants minimaux",
            {
                "fields": (
                    "minimum_deposit",
                    "minimum_withdrawal",
                    "reward_mini_withdrawal",
                    "minimum_solde",
                )
            },
        ),
        (
            "Bonus et Récompenses",
            {
                "fields": (
                    "bonus_percent",
                    "referral_bonus",
                    "deposit_reward",
                    "deposit_reward_percent",
                    "requires_deposit_to_view_coupon",
                    "minimun_deposit_before_view_coupon",
                    "requires_recent_deposit_to_view_coupon",
                )
            },
        ),
        (
            "My Solde — commissions",
            {
                "fields": (
                    "deposit_commission_percent",
                    "withdrawal_commission_percent",
                )
            },
        ),
        (
            "Versions et APK",
            {
                "fields": (
                    "min_version",
                    "last_version",
                    "dowload_apk_link",
                )
            },
        ),
        (
            "Réseaux par défaut & Marchands",
            {
                "fields": (
                    "wave_default_link",
                    "orange_default_link",
                    "mtn_default_link",
                    "moov_marchand_phone",
                    "mtn_marchand_phone",
                    "orange_marchand_phone",
                    "bf_moov_marchand_phone",
                    "bf_orange_marchand_phone",
                )
            },
        ),
        (
            "My Customer (WhatsApp & Chatbot)",
            {
                "fields": (
                    "use_whatsapp",
                    "use_chatbot",
                    "open_whatsapp_for_support",
                    "openwa_token",
                    "openwa_session_id",
                    "whatsapp_phone",
                ),
                "description": (
                    "Clé développeur My Customer (X-API-Key) + activation WhatsApp / chatbot. "
                    "Le Session ID est obsolète : la ligne WhatsApp se gère dans le dashboard My Customer."
                ),
            },
        ),
        (
            "Telegram & SMS",
            {
                "fields": (
                    "use_telegram",
                    "telegram",
                    "telegram_bot_username",
                    "telegram_bot_token",
                    "use_sms",
                )
            },
        ),
        (
            "Connect Pro",
            {
                "fields": (
                    "connect_pro_email",
                    "connect_pro_password",
                    "connect_pro_token",
                    "connect_pro_refresh",
                    "expired_connect_pro_token",
                    "connect_pro_base_url",
                )
            },
        ),
        (
            "Mobcash API",
            {
                "fields": (
                    "mobcash_api_key",
                    "mobcash_api_secret",
                )
            },
        ),
        (
            "Système de Coupons V2",
            {
                "fields": (
                    "coupon_enable",
                    "allow_all_users_publish_coupons",
                    "max_coupons_per_day",
                    "max_coupons_per_week",
                    "enable_coupon_monetization",
                    "monetization_amount",
                    "coupon_rating_points",
                    "minimum_coupon_withdrawal",
                    "payout_mode",
                    "min_withdrawal",
                    "max_withdrawal_monthly",
                    "auto_approve_withdrawal",
                )
            },
        ),
        (
            "Activation des fonctionnalités",
            {
                "fields": (
                    "crypto_enable",
                    "deposit_enable",
                    "withdraw_enable",
                    "registration_enabled",
                ),
                "description": "Activer ou désactiver les grandes fonctionnalités de la plateforme.",
            },
        ),
    )


@admin.register(Bonus)
class BonusAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "amount",
        "reason_bonus",
        "bonus_with",
        "bonus_delete",
        "created_at",
    )
    list_filter = ("bonus_with", "bonus_delete", "created_at")
    search_fields = ("user__username", "user__email", "reason_bonus")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)


@admin.register(Caisse)
class CaisseAdmin(admin.ModelAdmin):
    list_display = ("bet_app", "solde", "updated_at")
    list_filter = ("bet_app",)
    search_fields = ("bet_app__name",)
    readonly_fields = ("updated_at",)
    autocomplete_fields = ("bet_app",)

    fieldsets = (
        (None, {"fields": ("bet_app", "solde")}),
        ("Mise à jour", {"fields": ("updated_at",)}),
    )


@admin.register(CaisseBalanceSnapshot)
class CaisseBalanceSnapshotAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "bet_app",
        "solde",
        "type_trans",
        "amount",
        "network_name",
        "reference",
        "created_at",
    )
    list_filter = ("type_trans", "bet_app", "created_at")
    search_fields = ("reference", "network_name", "bet_app__name")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
    ordering = ("-created_at",)


# admin.site.register(Transaction)


@admin.register(WebhookLog)
class WebhookLogAdmin(admin.ModelAdmin):
    list_display = ("id", "api", "reference", "created_at")
    list_filter = ("api", "created_at")
    search_fields = ("api", "reference")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    inlines_classes = None  # défini après TransactionStatusHistoryInline

    list_display = (
        "id",
        "user",
        "telegram_user",
        "amount",
        "status",
        "type_trans",
        "api",
        "reference",
        "betmomo_operation_ref",
        "created_at",
        "validated_at",
    )
    list_filter = (
        "status",
        "type_trans",
        "api",
        "source",
        "network",
        "created_at",
    )
    search_fields = (
        "reference",
        "phone_number",
        "public_id",
    )
    readonly_fields = (
        "created_at",
        "validated_at",
        "wehook_receive_at",
        "webhook_data",
        "mobcash_response",
        "error_message",
        "transaction_link",
        "all_status",
    )
    ordering = ("-created_at",)
    date_hierarchy = "created_at"
    autocomplete_fields = ("user", "app", "network")
    actions = ["retry_withdrawal_action"]

    def retry_withdrawal_action(self, request, queryset):
        """
        Action Django admin : relance le payout des retraits sélectionnés
        (uniquement ceux qui ne sont pas encore acceptés/annulés).
        """
        from payment import relaunch_withdrawal

        skipped = []
        launched = []

        for tx in queryset:
            try:
                result = relaunch_withdrawal(tx.id, actor=f"admin Django {request.user}")
            except Exception as e:
                skipped.append(f"#{tx.id} ref={tx.reference} (erreur: {e})")
                continue
            if result["ok"]:
                launched.append(f"#{tx.id} ref={tx.reference} ({result['message']})")
            else:
                skipped.append(f"#{tx.id} ref={tx.reference} ({result['message']})")

        if launched:
            self.message_user(
                request,
                f"{len(launched)} retrait(s) relancé(s) : {', '.join(launched)}",
                level="success" if not skipped else "warning",
            )
        if skipped:
            self.message_user(
                request,
                f"{len(skipped)} retrait(s) ignoré(s) : {', '.join(skipped)}",
                level="warning",
            )

    retry_withdrawal_action.short_description = "🔄 Relancer le payout des retraits sélectionnés"

    fieldsets = (
        (
            "Informations de base",
            {
                "fields": (
                    "user",
                    "telegram_user",
                    "amount",
                    "net_payable_amout",
                    "deposit_reward_amount",
                    "reference",
                    "public_id",
                    "user_app_id",
                    "phone_number",
                )
            },
        ),
        (
            "Type & Statut",
            {
                "fields": (
                    "type_trans",
                    "status",
                    "source",
                    "api",
                    "network",
                    "app",
                    "withdriwal_code",
                    "otp_code",
                )
            },
        ),
        (
            "Suivi Webhook & État interne",
            {
                "fields": (
                    "already_process",
                    "payout_started",
                    "payout_done",
                    "event_send",
                    "fond_calculate",
                    "fixed_by_admin",
                )
            },
        ),
        (
            "Confirmation Webhook (Booléens)",
            {
                "fields": (
                    "success_webhook_send",
                    "fail_webhook_send",
                    "pending_webhook_send",
                    "timeout_webhook_send",
                )
            },
        ),
        (
            "Historique & Logs",
            {
                "fields": (
                    "all_status",
                    "webhook_data",
                    "mobcash_response",
                    "connect_pro_response",
                    "betmomo_operation_ref",
                    "error_message",
                    "message",
                    "transaction_link",
                )
            },
        ),
        (
            "Crypto",
            {
                "fields": (
                    "crypto",
                    "wallet_link",
                    "total_crypto",
                    "hash",
                    "fee",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            "Dates",
            {
                "fields": (
                    "created_at",
                    "validated_at",
                    "wehook_receive_at",
                )
            },
        ),
    )


@admin.register(Reward)
class RewardAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "amount",
        "referral_code_display",
        "share_link_display",
    )
    search_fields = ("user__username", "user__email", "user__referral_code")
    list_filter = ("user",)
    readonly_fields = ("referral_code_display", "share_link_display")

    # Pour afficher le code de parrainage dans l'admin
    def referral_code_display(self, obj):
        return obj.referral_code()

    referral_code_display.short_description = "Code de parrainage"

    # Pour afficher le lien de partage dans l'admin
    def share_link_display(self, obj):
        return obj.share_link()

    share_link_display.short_description = "Lien de partage"

    # Optionnel : si tu veux rendre les liens cliquables
    def share_link_display(self, obj):
        return f'<a href="{obj.share_link()}" target="_blank">Voir le lien</a>'

    share_link_display.allow_tags = True
    share_link_display.short_description = "Lien de partage"

@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    list_display = ("id", "enable", "created_at")
    list_filter = ("enable", "created_at")
    readonly_fields = ("id", "created_at")
    fieldsets = (
        (None, {"fields": ("id", "enable", "image")}),
        ("Metadata", {"fields": ("created_at",)}),
    )

admin.site.register(IDLink)
admin.site.register(Coupon)
admin.site.register(TestModel)
admin.site.register(RechargeMobcashBalance)
admin.site.register(UserCredit)

# Coupon System V2
admin.site.register(CouponV2)
admin.site.register(CouponRatingV2)
admin.site.register(CouponWallet)
admin.site.register(CouponPayout)
admin.site.register(CouponWithdrawal)
admin.site.register(AuthorComment)
admin.site.register(AuthorCouponRating)


class TransactionStatusHistoryInline(admin.TabularInline):
    model = TransactionStatusHistory
    extra = 0
    readonly_fields = ["old_status", "new_status", "trigger_source", "message", "trigger_data", "created_at"]
    can_delete = False
    ordering = ["-created_at"]
    show_change_link = False


# Injecter l'inline dans TransactionAdmin
TransactionAdmin.inlines = [TransactionStatusHistoryInline]


@admin.register(TransactionStatusHistory)
class TransactionStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ["transaction_ref", "old_status", "new_status", "trigger_source", "message", "created_at"]
    list_filter  = ["trigger_source", "new_status", "created_at"]
    search_fields = ["transaction__reference", "transaction__public_id", "message"]
    readonly_fields = ["transaction", "old_status", "new_status", "trigger_source", "trigger_data", "message", "created_at"]
    ordering = ["-created_at"]

    def transaction_ref(self, obj):
        return obj.transaction.reference or str(obj.transaction.id)
    transaction_ref.short_description = "Transaction Ref"


# ============================================================
# Cryptocurrency Admin
# ============================================================

@admin.register(Cryptocurrency)
class CryptocurrencyAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "symbol",
        "active_for_buy",
        "active_for_sale",
        "minimun_buy",
        "max_buy",
        "minimun_sale",
        "max_sale",
        "buy_dollar_marge",
        "sale_dollar_marge",
        "created_at",
    )
    list_filter = ("active_for_buy", "active_for_sale")
    search_fields = ("name", "code", "symbol")
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            "Informations de base",
            {
                "fields": (
                    "name",
                    "code",
                    "symbol",
                    "logo",
                    "amount",
                    "sale_adress",
                    "fee",
                )
            },
        ),
        (
            "Limites d'achat",
            {
                "fields": (
                    "active_for_buy",
                    "minimun_buy",
                    "max_buy",
                    "buy_dollar_marge",
                    "buy_price",
                )
            },
        ),
        (
            "Limites de vente",
            {
                "fields": (
                    "active_for_sale",
                    "minimun_sale",
                    "max_sale",
                    "sale_dollar_marge",
                    "sale_price",
                )
            },
        ),
        (
            "Metadata",
            {"fields": ("created_at", "updated_at")},
        ),
    )


@admin.register(LastPrice)
class LastPriceAdmin(admin.ModelAdmin):
    list_display = ("crypto_id", "price", "updated_at")
    search_fields = ("crypto_id",)
    ordering = ("-updated_at",)
    readonly_fields = ("updated_at",)


@admin.register(CryptoNetwork)
class CryptoNetworkAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "symbol",
        "crypto",
        "address",
        "fee",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active", "crypto")
    search_fields = ("name", "symbol", "address", "crypto__name", "crypto__code")
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")
    autocomplete_fields = ("crypto",)
    fieldsets = (
        (
            "Informations réseau",
            {
                "fields": (
                    "name",
                    "symbol",
                    "logo",
                    "crypto",
                    "address",
                    "fee",
                    "is_active",
                )
            },
        ),
        ("Metadata", {"fields": ("created_at", "updated_at")}),
    )


class CancellationDebtEventInline(admin.TabularInline):
    model = CancellationDebtEvent
    extra = 0
    readonly_fields = (
        "created_at",
        "event_type",
        "amount",
        "reference",
        "message",
        "transaction",
    )
    can_delete = False


@admin.register(CancellationDebtBlacklist)
class CancellationDebtBlacklistAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "debt_amount",
        "is_active",
        "updated_at",
        "created_at",
    )
    list_filter = ("is_active",)
    search_fields = (
        "phones",
        "bet_app_ids",
        "user_ids",
        "cancelled_references",
        "last_message",
    )
    readonly_fields = ("created_at", "updated_at")
    inlines = [CancellationDebtEventInline]


@admin.register(CancellationDebtEvent)
class CancellationDebtEventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "event_type",
        "amount",
        "reference",
        "blacklist",
        "created_at",
    )
    list_filter = ("event_type",)
    search_fields = ("reference", "message")
    readonly_fields = ("created_at",)


# ---------------------------------------------------------------------------
# Annulation paris (app Mobcash Cancel) : suivi + trace des étapes du téléphone
# ---------------------------------------------------------------------------
from django.utils.html import format_html  # noqa: E402

from .models import BettingCancelJob, MobcashTel  # noqa: E402


@admin.register(MobcashTel)
class MobcashTelAdmin(admin.ModelAdmin):
    """Créer un téléphone : choisir l'app, le Code Mobcash (6 caractères) est généré."""

    list_display = ("code", "app", "label", "is_active", "last_seen_at", "app_version", "device_info", "created_at")
    list_filter = ("app", "is_active")
    search_fields = ("code", "label", "app__name")
    list_editable = ("is_active",)
    readonly_fields = ("code", "last_seen_at", "app_version", "device_info", "created_at")
    fields = ("code", "app", "label", "is_active", "last_seen_at", "app_version", "device_info", "created_at")


@admin.register(BettingCancelJob)
class BettingCancelJobAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "user_bet_id",
        "amount",
        "status",
        "app",
        "mobcash_tel",
        "par_admin",
        "short_result",
        "created_at",
        "claimed_at",
        "finished_at",
    )
    list_filter = ("status", "app", "created_at")
    search_fields = ("reference", "user_bet_id", "connect_transaction_uid", "id", "mobcash_tel__code")
    date_hierarchy = "created_at"
    readonly_fields = [f.name for f in BettingCancelJob._meta.fields] + ["trace_telephone"]
    exclude = ()

    @admin.display(description="Admin")
    def par_admin(self, obj):
        rr = obj.raw_result if isinstance(obj.raw_result, dict) else {}
        actor = rr.get("finished_by") or rr.get("claimed_by") or {}
        return actor.get("admin_email") or actor.get("admin_id") or "—"

    @admin.display(description="Résultat")
    def short_result(self, obj):
        return (obj.result_message or "")[:80]

    @admin.display(description="Trace téléphone (étapes)")
    def trace_telephone(self, obj):
        rr = obj.raw_result if isinstance(obj.raw_result, dict) else {}
        lines = rr.get("trace") or []
        if not lines:
            return "—"
        head = f"{rr.get('device', '')} · app {rr.get('app_version', '')}\n\n"
        return format_html(
            '<pre style="white-space:pre-wrap;max-height:480px;overflow:auto">{}</pre>',
            head + "\n".join(str(l) for l in lines),
        )

    def has_add_permission(self, request):
        return False
