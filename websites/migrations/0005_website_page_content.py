from django.db import migrations


class Migration(migrations.Migration):
    """Does nothing on purpose.

    This change and 0006_add_page_content_field both added the column page_content, so a new, empty
    database could not be set up. 0006 adds it now. This file stays because 0006_merge_20260320_2036
    builds on it and databases that exist already have it on their list.
    """

    dependencies = [
        ('websites', '0004_websiteverification_detailed_report'),
    ]

    operations = [
    ]
