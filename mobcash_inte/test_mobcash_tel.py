"""Code Mobcash : un job d'annulation ne va qu'aux téléphones de son app."""
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import AppName
from mobcash_inte.models import BettingCancelJob, MobcashTel, app_for_platform, normalize_platform_name

AUTH = "mobcash_inte.betting_cancel_views.authorize_device"
ADMIN = (True, {"admin_id": "1", "admin_email": "admin@x"})


class MobcashTelTests(TestCase):
    def setUp(self):
        self.winwin = AppName.objects.create(name="WinWin.bet")
        self.xbet = AppName.objects.create(name="1xBet")
        self.tel_winwin = MobcashTel.objects.create(app=self.winwin, label="Tel 1")
        self.tel_xbet = MobcashTel.objects.create(app=self.xbet)
        self.c = APIClient()

    def _job(self, platform, ref):
        return BettingCancelJob.objects.create(
            user_bet_id="123", reference=ref, platform=platform, app=app_for_platform(platform)
        )

    def _next(self, code=None):
        headers = {"HTTP_X_MOBCASH_CODE": code} if code else {}
        with mock.patch(AUTH, return_value=ADMIN):
            return self.c.get("/api/v1/device/cancel-jobs/next/", **headers)

    def test_code_is_six_unambiguous_chars(self):
        code = self.tel_winwin.code
        self.assertEqual(len(code), 6)
        self.assertFalse(set(code) & set("01OI"))
        self.assertNotEqual(code, self.tel_xbet.code)

    def test_platform_matches_app_ignoring_case_and_punctuation(self):
        self.assertEqual(normalize_platform_name("Winwin.bet"), "winwinbet")
        self.assertEqual(app_for_platform("Winwin.bet"), self.winwin)
        self.assertEqual(app_for_platform("1XBET"), self.xbet)
        self.assertIsNone(app_for_platform("my Mobcash"))

    def test_job_goes_only_to_phone_of_its_app(self):
        job = self._job("Winwin.bet", "BET-1")
        r = self._next(self.tel_xbet.code)
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.json()["job"])
        r = self._next(self.tel_winwin.code.lower())
        self.assertEqual(r.json()["job"]["id"], str(job.id))
        job.refresh_from_db()
        self.assertEqual(job.status, "processing")
        self.assertEqual(job.mobcash_tel, self.tel_winwin)

    def test_two_phones_same_app_take_turns(self):
        second = MobcashTel.objects.create(app=self.winwin)
        j1, j2 = self._job("Winwin.bet", "BET-1"), self._job("Winwin.bet", "BET-2")
        self.assertEqual(self._next(self.tel_winwin.code).json()["job"]["id"], str(j1.id))
        self.assertEqual(self._next(second.code).json()["job"]["id"], str(j2.id))

    def test_unknown_platform_stays_pending(self):
        job = self._job("my Mobcash", "BET-3")
        self.assertIsNone(self._next(self.tel_winwin.code).json()["job"])
        self.assertIsNone(self._next(self.tel_xbet.code).json()["job"])
        job.refresh_from_db()
        self.assertEqual(job.status, "pending")

    def test_no_or_disabled_code_gets_nothing(self):
        self._job("Winwin.bet", "BET-4")
        self.assertEqual(self._next().status_code, 403)
        self.tel_winwin.is_active = False
        self.tel_winwin.save()
        self.assertEqual(self._next(self.tel_winwin.code).status_code, 403)

    def test_link_returns_app(self):
        with mock.patch(AUTH, return_value=ADMIN):
            ok = self.c.post("/api/v1/device/mobcash-tel/link/", {"code": self.tel_winwin.code}, format="json")
            bad = self.c.post("/api/v1/device/mobcash-tel/link/", {"code": "ZZZZZZ"}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["tel"]["app"], "WinWin.bet")
        self.assertEqual(bad.status_code, 404)

    def test_connect_create_sets_app(self):
        with mock.patch("mobcash_inte.betting_cancel_views.verify_connect_hmac", return_value=(True, "")):
            r = self.c.post(
                "/api/v1/connect/betting-cancel/",
                {"user_bet_id": "9", "reference": "BET-5", "platform": "Winwin.bet"},
                format="json",
            )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(BettingCancelJob.objects.get(reference="BET-5").app, self.winwin)
