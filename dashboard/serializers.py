from rest_framework import serializers
from .models import ReportReview,ModerationAction
from core.serialiserz import CreatePostSerializer,CommentSerializer
from accounts.serializers import CreatorUserSerializer

class ReportReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportReview
        fields = '__all__'
        read_only_fields = [
            'post_report',
            'comment_report',
            'reviewed_by',
            'reviewed_at',
        ]


class ModerationActionSerializer(serializers.ModelSerializer):
    moderator = CreatorUserSerializer(read_only=True)
    target_user = CreatorUserSerializer(read_only=True)
    post = CreatePostSerializer(read_only=True)
    comment = CommentSerializer(read_only=True)

    class Meta:
        model = ModerationAction
        fields = '__all__'

class ModerationActionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModerationAction
        fields = [
            'post',
            'comment',
            'target_user',
            'action_type',
            'description',
        ]