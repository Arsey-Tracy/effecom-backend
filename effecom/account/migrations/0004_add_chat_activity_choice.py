from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("account", "0003_add_stt_activity_choice"),
    ]

    operations = [
        migrations.AlterField(
            model_name="activity",
            name="tool",
            field=models.CharField(
                choices=[
                    ("tts", "Text-to-Speech"),
                    ("stt", "Speech-to-Text"),
                    ("translation", "Translation"),
                    ("chat", "Chat"),
                ],
                max_length=16,
            ),
        ),
    ]
