from django.urls import path, include
from . import views
from .my_solde import MySoldeView
from .whatsapp_line_views import (
    WhatsAppLineConnectView,
    WhatsAppLineLogoutView,
    WhatsAppLineStatusView,
)
from predictions.admin_views import PredictionAdminListView, PredictionAdminDetailView
from .chatbot_webhook import ChatbotHumanMessagesView, ChatbotWebhookView
from .support_lookup import (
    PublicTransactionLookupView,
    PublicTransactionConfirmPaymentView,
    PublicTransactionVerifySmsProofView,
    PublicTransactionConfirmWithdrawalView,
    PublicTransactionRetryDepositView,
    PublicTransactionExpireView,
)
from .services_availability import PublicServicesAvailabilityView
from .betting_cancel_views import (
    ConnectBettingCancelView,
    DeviceCancelJobNextView,
    DeviceCancelJobResultView,
    MobcashTelAdminDetailView,
    MobcashTelAdminListView,
    MobcashTelAdminStatusView,
)
from rest_framework.routers import DefaultRouter
from fcm_django.api.rest_framework import FCMDeviceAuthorizedViewSet

router = DefaultRouter()
router.register("devices", FCMDeviceAuthorizedViewSet)
router.register(r"user-phone", views.UserPhoneViewSet, basename="user-phone")
router.register(r"user-app-id", views.IDLinkViews, basename="user-app-id")
router.register(r"crypto-network", views.CryptoNetworkView, basename="crypto-network")

app_name = "mobcash_inte"
urlpatterns = [
    path("connect-pro-webhook", views.ConnectProWebhook.as_view()),
    path("feexpay-webhook", views.FeexpayWebhook.as_view()),
    path("autopayer-webhook", views.AutoPayerWebhook.as_view()),
    path("autopayer-networks", views.AutoPayerNetworksView.as_view()),
    path("", include(router.urls)),
    path("network", views.CreateNetworkView.as_view(), name="network"),
    path("network/<int:pk>", views.DetailsNetworkView.as_view()),
    path("plateform", views.CreateAppName.as_view()),
    path("app_name", views.BetAppName.as_view()),
    path("plateform/<str:pk>", views.DetailAppName.as_view()),
    path("notification", views.NotificationView.as_view()),
    path("delete-notification", views.ReadAllNotificaation.as_view()),
    path("read-notification", views.ReadNotificationView.as_view()),
    path("bot-transaction-deposit", views.BotDepositTransactionViews.as_view()),
    path("bot-transaction-withdrawal", views.BotWithdrawalTransactionViews.as_view()),
    path("transaction-deposit", views.CreateDepositTransactionViews.as_view()),
    path("transaction-withdrawal", views.WithdrawalTransactionViews.as_view()),
    path("transaction-bonus", views.CreateBonusDepositTransactionViews.as_view()),
    path("transaction-reward", views.RewardTransactionViews.as_view()),
    path("reward", views.GetRewardView.as_view()),
    path("bonus", views.GetBonus.as_view()),
    path("create-bonus", views.CreateBonusView.as_view()),
    path("transaction-history", views.HistoryTransactionViews.as_view()),
    path("transaction-detail", views.TransactionDetailView.as_view()),
    path("change-transaction", views.ChangeTransactionStatus.as_view()),
    path("setting", views.SettingViews.as_view()),
    path("v2/setting/", views.SettingMobileView.as_view()),
    path("validate-version", views.ValidateVersionView.as_view()),
    path("deposit", views.CreateDeposit.as_view()),
    path("list-deposit", views.ListDeposit.as_view()),
    path("caisses", views.ListCaisse.as_view()),
    path("upload", views.UploadFileView.as_view()),
    path("upload/file", views.UploadFileView.as_view()),
    path("search-user", views.SearchUserBet.as_view()),
    path("v2/chatbot/message/", views.ChatbotMessageView.as_view()),
    path("v2/chatbot/mark-read/", views.ChatbotMarkReadView.as_view()),
    path("v2/chatbot/webhook/", ChatbotWebhookView.as_view()),
    path("v2/chatbot/human-messages/", ChatbotHumanMessagesView.as_view()),
    path(
        "public/transaction-lookup",
        PublicTransactionLookupView.as_view(),
        name="public-transaction-lookup",
    ),
    path(
        "public/transaction-lookup/confirm-payment",
        PublicTransactionConfirmPaymentView.as_view(),
        name="public-transaction-confirm-payment",
    ),
    path(
        "public/transaction-lookup/verify-sms-proof",
        PublicTransactionVerifySmsProofView.as_view(),
        name="public-transaction-verify-sms-proof",
    ),
    path(
        "public/transaction-lookup/confirm-withdrawal",
        PublicTransactionConfirmWithdrawalView.as_view(),
        name="public-transaction-confirm-withdrawal",
    ),
    path(
        "public/transaction-lookup/retry-deposit",
        PublicTransactionRetryDepositView.as_view(),
        name="public-transaction-retry-deposit",
    ),
    path(
        "public/expire-transaction",
        PublicTransactionExpireView.as_view(),
        name="public-expire-transaction",
    ),
    path(
        "public/services-availability",
        PublicServicesAvailabilityView.as_view(),
        name="public-services-availability",
    ),
    path("coupon", views.CreateCoupon.as_view()),
    path("coupon/<int:pk>", views.CouponDetailAPIView.as_view()),
    path("mobcash-tels/status", MobcashTelAdminStatusView.as_view(), name="mobcash-tels-status"),
    path("mobcash-tels", MobcashTelAdminListView.as_view(), name="mobcash-tels"),
    path("mobcash-tels/<uuid:pk>", MobcashTelAdminDetailView.as_view(), name="mobcash-tel-detail"),
    path(
        "cancellation-debt-blacklist",
        views.CancellationDebtBlacklistListView.as_view(),
        name="cancellation-debt-blacklist",
    ),
    path(
        "cancellation-debt-blacklist/<int:pk>",
        views.CancellationDebtBlacklistDetailView.as_view(),
        name="cancellation-debt-blacklist-detail",
    ),
    path("ann", views.CreateAdvertisementViews.as_view()),
    path("ann/<str:pk>", views.DetailsAdvertisementViews.as_view()),
    path("statistics", views.StatisticsView.as_view()),
    path("my-solde", MySoldeView.as_view(), name="my-solde"),
    path("whatsapp-line", WhatsAppLineStatusView.as_view()),
    path("whatsapp-line/connect", WhatsAppLineConnectView.as_view()),
    path("whatsapp-line/logout", WhatsAppLineLogoutView.as_view()),
    path("predictions", PredictionAdminListView.as_view(), name="admin-predictions"),
    path(
        "predictions/<int:pk>",
        PredictionAdminDetailView.as_view(),
        name="admin-prediction-detail",
    ),
    path("balance", views.APIBalanceView.as_view()),
    path("mobcash-balance", views.MobCashBalance.as_view()),
    path("show-transaction-status", views.TransactionStatus.as_view()),
    path("test-views", views.TestAPIViews.as_view()),
    path("recharge-mobcash-balance", views.RechargeMobcashBalanceView.as_view()),
    path("update-caisse-balance", views.UpdateCaisseBalanceView.as_view()),
    path("process-transaction", views.ProcessTransactionView.as_view()),
    path("update-transaction-status", views.UpdateTransactionStatusView.as_view()),
    path("transaction-status-history", views.TransactionStatusHistoryView.as_view()),
    path(
        "change-transaction-status-manuel",
        views.ChangeTransactionStatusManuelViews.as_view(),
    ),
    path("finalize-transaction", views.FinalizeDepositTransaction.as_view()),
    path(
        "public/finalize-transaction",
        views.PublicFinalizeDepositTransaction.as_view(),
        name="public-finalize-transaction",
    ),
    path(
        "last-transaction", views.LastTransactionView.as_view(), name="last-transaction"
    ),
    path(
        "cancel-transaction",
        views.CancelTransactionView.as_view(),
        name="cancel-transaction",
    ),
    # Alias sous /mobcash/… (même vues que /api/v1/…)
    path(
        "connect/betting-cancel/",
        ConnectBettingCancelView.as_view(),
        name="connect-betting-cancel",
    ),
    path(
        "device/cancel-jobs/next/",
        DeviceCancelJobNextView.as_view(),
        name="device-cancel-job-next",
    ),
    path(
        "device/cancel-jobs/<uuid:uid>/result/",
        DeviceCancelJobResultView.as_view(),
        name="device-cancel-job-result",
    ),
    path(
        "finalize-transaction-user",
        views.FinalizeDepositTransactionByUser.as_view(),
        name="finalize-transaction-user",
    ),
    path("download-apk", views.DownloadAPKView.as_view(), name="download-apk"),
    path("new-key", views.RegenerateKey.as_view(), name="partner-regenerate-key"),
    path(
        "partner-transaction",
        views.CreatePartnerTransactionView.as_view(),
        name="partner-transaction",
    ),
    path(
        "partner-transaction-details",
        views.PartnerTransactionStatusView.as_view(),
        name="partner-transaction-status",
    ),

    path(
        "retry-withdrawal",
        views.RetryWithdrawalView.as_view(),
        name="retry-withdrawal",
    ),
    # ============================================================
    # Coupon System V2 Routes
    # ============================================================
    path("v2/coupons", views.CouponV2View.as_view(), name="coupon-v2-list"),
    path("v2/coupons/<uuid:pk>", views.CouponV2DetailView.as_view(), name="coupon-v2-detail"),
    path("v2/coupons/<uuid:pk>/vote", views.VoteCouponV2View.as_view(), name="coupon-v2-vote"),
    path("v2/coupon-wallet", views.CouponWalletView.as_view(), name="coupon-wallet"),
    path("v2/coupon-wallet-withdraw", views.CouponWithdrawalView.as_view(), name="coupon-wallet-withdraw"),
    path("v2/coupon-wallet-payouts", views.CouponPayoutListView.as_view(), name="coupon-wallet-payouts"),
    path("v2/author-comments", views.AuthorCommentView.as_view(), name="author-comments"),
    path("v2/author-comments/<uuid:pk>", views.AuthorCommentDetailView.as_view(), name="author-comment-detail"),
    path("v2/author-ratings", views.AuthorRatingView.as_view(), name="author-ratings"),
    path("v2/user/coupon-stats", views.UserCouponStatsView.as_view(), name="user-coupon-stats"),
    path("v2/author-stats/<uuid:user_id>", views.AuthorStatsView.as_view(), name="author-stats"),

    # ============================================================
    # Cryptocurrency Routes
    # ============================================================
    path("crypto/v2", views.CreateCryptocurrencyV2.as_view(), name="crypto-v2-list"),
    path("crypto/v2/<int:pk>", views.DetailsCryptocurrencyV2.as_view(), name="crypto-v2-detail"),
    path("crypto", views.CreateCryptocurrency.as_view(), name="crypto-list"),
    path("crypto/<int:pk>", views.DetailsCryptocurrency.as_view(), name="crypto-detail"),
    path("buy-crypto", views.CreateCryptoBuyTransactionView.as_view(), name="crypto-buy"),
    path("sale-crypto", views.CreateCryptoSaleTransactionView.as_view(), name="crypto-sale"),
    path("buy-crypto/v2", views.CreateBuyCryptoViewV2.as_view(), name="crypto-buy-v2"),
    path("sale-crypto/v2", views.CreateSaleCryptoViewV2.as_view(), name="crypto-sale-v2"),
    path("crypto-approve", views.ApproveCryptoTransactionView.as_view(), name="crypto-approve"),
    path("crypto-network-qrcode", views.CryptoNetworkQRCodeView.as_view(), name="crypto-network-qrcode"),
    path("crypto-network-qrcode-image", views.CryptoNetworkQRCodeImageView.as_view(), name="crypto-network-qrcode-image"),
]
