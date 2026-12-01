from django.db.models import Count, Value, FloatField
from django.db.models import (ExpressionWrapper, F,
                              DurationField)
from django.db.models import Subquery
from django.db.models.functions import Now, Extract,Power
from rest_framework.generics import ListAPIView
from accounts.models import Blocklist
from core.models import CreatePost
from core.serialiserz import CreatePostSerializer
from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
class HomeViewSet(ListAPIView):
    serializer_class = CreatePostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        block_by_me = Blocklist.objects.filter(
            blocker = user
        ).values('blocked_id')

        block_me = Blocklist.objects.filter(
            blocked = user
        ).values('blocker_id')


        return CreatePost.objects.filter(
            is_allowed=True,
            community__memberships__user = user,
            community__active=True
        ).exclude(
            Q(user__id__in=Subquery(block_by_me)) |
            Q(user__id__in=Subquery(block_me))
        ).order_by('-created_at').distinct()


class ExploreViewSet(ListAPIView):
    serializer_class = CreatePostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        blocked_by_me = Blocklist.objects.filter(
            blocker=user
        ).values('blocked_id')

        blocked_me = Blocklist.objects.filter(
            blocked=user
        ).values('blocker_id')

        explore_score = CreatePost.objects.filter(
            is_allowed=True,
            published_at__isnull=False,
            community__active=True
        ).exclude(
            Q(user_id__in=Subquery(blocked_by_me)) |
            Q(user_id__in=Subquery(blocked_me))
        ).annotate(
            like_count=Count('like', distinct=True),
            comment_count=Count('comment', distinct=True)
        ).annotate(
            time_passed=ExpressionWrapper(
                Now() - F('published_at'),
                output_field=DurationField()
            )
        ).annotate(
            hour_passed=ExpressionWrapper(
                Extract(
                    F('time_passed'),
                    'epoch',
                    output_field=FloatField()
                ) / Value(3600.0),
                output_field=FloatField()
            )
        )

        explore_score = explore_score.annotate(
            trend_score=(
                (F('like_count') + 2 * F('comment_count')) /
                Power(F('hour_passed') + Value(2.0), Value(1.5))
            )
        ).order_by('-trend_score')

        return explore_score