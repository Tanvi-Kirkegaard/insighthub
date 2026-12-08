from django.db import migrations


def create_survey_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")

    db_alias = schema_editor.connection.alias

    manager_permissions = {
        "topic": ["add", "change", "delete", "view"],
        "survey": ["add", "change", "delete", "view"],
        "question": ["add", "change", "delete", "view"],
        "choice": ["add", "change", "delete", "view"],
    }

    contributor_permissions = {
        "topic": ["view"],
        "survey": ["add", "view"],
        "question": ["add", "view"],
        "choice": ["add", "view"],
    }

    model_apps = {
        "topic": "catalogue",
        "survey": "surveys",
        "question": "surveys",
        "choice": "surveys",
    }

    def assign_permissions(group, permission_map):
        permissions = []

        for model_name, actions in permission_map.items():
            app_label = model_apps[model_name]

            content_type, _ = ContentType.objects.using(
                db_alias
            ).get_or_create(
                app_label=app_label,
                model=model_name,
            )

            for action in actions:
                codename = f"{action}_{model_name}"

                permission, _ = Permission.objects.using(
                    db_alias
                ).get_or_create(
                    content_type=content_type,
                    codename=codename,
                    defaults={
                        "name": (
                            f"Can {action} {model_name}"
                        ),
                    },
                )

                permissions.append(permission)

        group.permissions.set(permissions)

    managers, _ = Group.objects.using(
        db_alias
    ).get_or_create(
        name="Survey Managers"
    )

    contributors, _ = Group.objects.using(
        db_alias
    ).get_or_create(
        name="Survey Contributors"
    )

    assign_permissions(
        managers,
        manager_permissions,
    )

    assign_permissions(
        contributors,
        contributor_permissions,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
        ("catalogue", "0001_initial"),
        ("surveys", "0006_survey_collaborators"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.RunPython(
            create_survey_groups,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
