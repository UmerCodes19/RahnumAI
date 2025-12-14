from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0008_alter_chatmembership_id_alter_chatmessage_id_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='chatroom',
            name='course',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='chat_rooms', to='main.course'),
        ),
        migrations.AddField(
            model_name='chatroom',
            name='is_global',
            field=models.BooleanField(default=False),
        ),
        migrations.AddConstraint(
            model_name='chatroom',
            constraint=models.UniqueConstraint(condition=models.Q(('is_global', True)), fields=('is_global',), name='single_global_chat_room_constraint'),
        ),
    ]
