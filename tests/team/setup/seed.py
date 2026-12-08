"""
SQE team seed script - synthetic data only.

Run INSIDE the DefectDojo uwsgi container (Django context):

    docker compose exec -T uwsgi python manage.py shell < tests/team/setup/seed.py

It is idempotent: every object it owns is prefixed with "SQE-" and is deleted and
re-created on every run, so the same script is the reset step between test runs.
It prints a single JSON line starting with SEED_JSON= that the host-side wrapper
(tests/team/setup/reset.sh) writes to tests/team/setup/.seed.json for the tests.

Synthetic accounts (passwords are test-only and must never be reused):
  sqe_staff    - is_staff=True, not superuser      -> role "Security Lead (staff)"
  sqe_member   - is_staff=False, authorized on SQE-Product-RA-On and SQE-Product-RA-Off
                                                    -> role "Product Analyst (member)"
  sqe_outsider - is_staff=False, no product access  -> negative-control account
"""
import json
import os
from datetime import timedelta

from django.utils import timezone
from rest_framework.authtoken.models import Token

from dojo.models import (
    Dojo_User,
    Engagement,
    Finding,
    Product,
    Product_Type,
    SLA_Configuration,
    System_Settings,
    Test,
    Test_Type,
)

PREFIX = "SQE-"
PASSWORD = os.environ.get("SQE_TEST_PASSWORD", "Sqe-Test-Only-2026!")


def reset_owned_objects():
    # Cascades: Product_Type -> Product -> Engagement -> Test -> Finding
    for pt in Product_Type.objects.filter(name__startswith=PREFIX):
        for product in Product.objects.filter(prod_type=pt):
            Finding.objects.filter(test__engagement__product=product).delete()
            product.delete()
        pt.delete()
    SLA_Configuration.objects.filter(name__startswith=PREFIX).delete()


def upsert_user(username, *, is_staff):
    user, _ = Dojo_User.objects.get_or_create(username=username)
    user.email = f"{username}@sqe.invalid"
    user.first_name = username.split("_")[1].title()
    user.last_name = "SQE"
    user.is_staff = is_staff
    user.is_superuser = False
    user.is_active = True
    user.set_password(PASSWORD)
    user.save()
    # A forced password reset would block both the login page and the API token
    # (dojo/user/authentication.py) - test accounts must never owe one.
    info = getattr(user, "usercontactinfo", None)
    if info is not None and info.force_password_reset:
        info.force_password_reset = False
        info.save()
    Token.objects.filter(user=user).delete()
    token = Token.objects.create(user=user)
    return user, token.key


def build_product(name, prod_type, sla, *, simple_ra):
    product = Product.objects.create(
        name=name,
        description="Synthetic product for SQE final project",
        prod_type=prod_type,
        sla_configuration=sla,
        enable_simple_risk_acceptance=simple_ra,
        enable_full_risk_acceptance=True,
    )
    today = timezone.now()
    engagement = Engagement.objects.create(
        name=f"{name} Engagement",
        product=product,
        target_start=today.date(),
        target_end=(today + timedelta(days=30)).date(),
    )
    test_type, _ = Test_Type.objects.get_or_create(name="Manual Code Review")
    test = Test.objects.create(
        engagement=engagement,
        test_type=test_type,
        title=f"{name} Test",
        target_start=today,
        target_end=today + timedelta(days=30),
    )
    return product, engagement, test, test_type


def main():
    reset_owned_objects()

    settings = System_Settings.objects.get(no_cache=True)
    settings.enable_finding_sla = True
    settings.enable_deduplication = False   # deterministic counts; dedup is out of scope
    settings.save()

    sla = SLA_Configuration.objects.create(
        name=f"{PREFIX}SLA", critical=7, high=30, medium=90, low=120,
        enforce_critical=True, enforce_high=True, enforce_medium=True, enforce_low=True,
    )
    prod_type = Product_Type.objects.create(name=f"{PREFIX}Org")

    p_on, e_on, t_on, tt = build_product(f"{PREFIX}Product-RA-On", prod_type, sla, simple_ra=True)
    p_off, e_off, t_off, _ = build_product(f"{PREFIX}Product-RA-Off", prod_type, sla, simple_ra=False)
    p_hidden, _, t_hidden, _ = build_product(f"{PREFIX}Product-Hidden", prod_type, sla, simple_ra=True)

    staff, staff_token = upsert_user("sqe_staff", is_staff=True)
    member, member_token = upsert_user("sqe_member", is_staff=False)
    outsider, outsider_token = upsert_user("sqe_outsider", is_staff=False)

    # OS authorization model (dojo/authorization/authorization.py): non-staff users act
    # through Product.authorized_users membership; staff bypass view/add/edit and are
    # the only non-superusers allowed to delete.
    p_on.authorized_users.add(member)
    p_off.authorized_users.add(member)

    # One pre-existing hidden finding so the outsider has something to be denied.
    hidden = Finding(
        test=t_hidden, title="SQE hidden finding", severity="High",
        description="Synthetic", active=True, verified=False, reporter=staff,
    )
    hidden.save()

    out = {
        "password": PASSWORD,
        "users": {
            "staff": {"id": staff.id, "username": staff.username, "token": staff_token},
            "member": {"id": member.id, "username": member.username, "token": member_token},
            "outsider": {"id": outsider.id, "username": outsider.username, "token": outsider_token},
        },
        "test_type_id": tt.id,
        "products": {
            "ra_on": {"product": p_on.id, "engagement": e_on.id, "test": t_on.id},
            "ra_off": {"product": p_off.id, "engagement": e_off.id, "test": t_off.id},
            "hidden": {"product": p_hidden.id, "test": t_hidden.id, "finding": hidden.id},
        },
        "sla": {"critical": 7, "high": 30, "medium": 90, "low": 120},
    }
    print("SEED_JSON=" + json.dumps(out))


main()
