from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("dojo", "0315_relabel_neutral_seed_and_unique_name")]
    operations = [
        migrations.AddField(
            model_name="finding",
            name="api_create_digest",
            field=models.CharField(max_length=64, null=True, blank=True, editable=False, db_index=True),
        ),
    ]
