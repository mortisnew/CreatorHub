from django.db import models
from django.db.models.query_utils import Q

from accounts.models import CreatorUser

class ReportReview(models.Model):
    class ReportStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        RESOLVED = 'resolved', 'Resolved'
        REVIEWED = 'reviewed', 'Reviewed'
        REJECTED = 'rejected', 'Rejected'

    post_report = models.OneToOneField(
        'core.ReportPost',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='review'
    )
    comment_report = models.OneToOneField(
        'core.ReportComment',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='review'
    )


    status = models.CharField(max_length=20,choices=ReportStatus.choices,
                              default=ReportStatus.pending)
    reviewed_by = models.ForeignKey(CreatorUser, on_delete=models.SET_NULL,
                                    null=True,blank=True,related_name='reviewed_reports'
                                    )
    reviewed_at = models.DateTimeField(blank=True, null=True)
    resolution_note = models.TextField(max_length=500,blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                        Q(post_report__isnull=False, comment_report__isnull=True) |
                        Q(post_report__isnull=True, comment_report__isnull=False)
                ),
                name='report_review_exactly_one_target'
            )
        ]

    def __str__(self):
        return f'Report By = {self.pk} '

class ModerationAction(models.Model):
    class ActionType(models.TextChoices):
        POST_REMOVED = 'post_removed', 'Post Removed'
        COMMENT_REMOVED = 'comment_removed', 'Comment Removed'
        USER_BANNED = 'user_banned', 'User Banned'
        USER_UNBANNED = 'user_unbanned', 'User Unbanned'
        USER_SUSPENDED = 'user_suspended', 'User Suspended'
        USER_UNSUSPENDED = 'user_unsuspended', 'User Unsuspended'
        REPORT_RESOLVED = 'report_resolved', 'Report Resolved'
        REPORT_REJECTED = 'report_rejected', 'Report Rejected'
        POST_REPORTED = 'post_reported', 'Post Reported'
        COMMENT_REPORTED = 'comment_reported', 'Comment Reported'
    moderator = models.ForeignKey(
        CreatorUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='moderation_actions'
    )
    post = models.ForeignKey(
        'core.CreatePost',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    comment = models.ForeignKey(
        'core.Comment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    target_user = models.ForeignKey(
        CreatorUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='moderation_targets'
    )
    action_type = models.CharField(
        max_length=30,
        choices=ActionType.choices
    )
    description = models.TextField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.action_type} - Moderator: {self.moderator_id}'