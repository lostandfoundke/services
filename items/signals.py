from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.conf import settings
from core.models import AuditLog
from .models import LostItem, FoundItem, MatchRecord


@receiver(post_save, sender=LostItem)
def log_lost_item_changes(sender, instance, created, **kwargs):
    """Log lost item changes"""
    action = 'create' if created else 'update'
    AuditLog.objects.create(
        actor=instance.owner,
        action_type=action,
        object_type='LostItem',
        object_id=str(instance.id),
        details=f'Lost item {instance.name_or_id} {action}d - Status: {instance.status}'
    )
    
    # Trigger matching if published
    if not created and instance.is_published and instance.status == 'published':
        from payments.mpesa import MpesaClient
        try:
            mpesa_client = MpesaClient()
            mpesa_client.trigger_matching(instance)
        except Exception as e:
            print(f"Error triggering matching: {e}")


@receiver(post_save, sender=FoundItem)
def log_found_item_changes(sender, instance, created, **kwargs):
    """Log found item changes"""
    action = 'create' if created else 'update'
    AuditLog.objects.create(
        actor=instance.finder,
        action_type=action,
        object_type='FoundItem',
        object_id=str(instance.id),
        details=f'Found item {instance.name_or_id or "Unknown"} {action}d - Status: {instance.status}'
    )


@receiver(post_save, sender=MatchRecord)
def log_match_changes(sender, instance, created, **kwargs):
    """Log match record changes"""
    action = 'create' if created else 'update'
    AuditLog.objects.create(
        action_type=action,
        object_type='MatchRecord',
        object_id=str(instance.id),
        details=f'Match {instance.id} {action}d - Status: {instance.status}, Confidence: {instance.confidence_score:.2f}'
    )
    
    # Send notifications for new matches
    if created:
        from payments.mpesa import MpesaClient
        try:
            mpesa_client = MpesaClient()
            mpesa_client.send_match_notifications(instance)
        except Exception as e:
            print(f"Error sending match notifications: {e}")


@receiver(pre_save, sender=LostItem)
def check_lost_item_status_change(sender, instance, **kwargs):
    """Check if lost item status is changing"""
    if instance.pk:
        try:
            old_instance = LostItem.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                # Log status change
                AuditLog.objects.create(
                    actor=instance.owner,
                    action_type='update',
                    object_type='LostItem',
                    object_id=str(instance.id),
                    details=f'Lost item {instance.name_or_id} status changed from {old_instance.status} to {instance.status}'
                )
        except LostItem.DoesNotExist:
            pass


@receiver(pre_save, sender=FoundItem)
def check_found_item_status_change(sender, instance, **kwargs):
    """Check if found item status is changing"""
    if instance.pk:
        try:
            old_instance = FoundItem.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                # Log status change
                AuditLog.objects.create(
                    actor=instance.finder,
                    action_type='update',
                    object_type='FoundItem',
                    object_id=str(instance.id),
                    details=f'Found item {instance.name_or_id or "Unknown"} status changed from {old_instance.status} to {instance.status}'
                )
        except FoundItem.DoesNotExist:
            pass