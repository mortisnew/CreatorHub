from rest_framework import viewsets
from rest_framework.response import Response
from django.utils import timezone
from datetime import time, datetime
from accounts.models import CreatorUser
from accounts.serializers import CreatorUserSerializer
from core.models import Community
from core.serialiserz import CommunitySerializer
from .models import ReportReview, ModerationAction
from .serializers import (ReportReviewSerializer,
                          ModerationActionCreateSerializer,ModerationActionSerializer)
from rest_framework.decorators import action
from rest_framework import status
from permission import IsSuperAdmin


class ReportView(viewsets.GenericViewSet):
    queryset = ReportReview.objects.all()
    serializer_class = ReportReviewSerializer
    permission_classes = [IsSuperAdmin]

    def get_queryset(self):
        return ReportReview.objects.filter(
            status=ReportReview.RepostStatus.PENDING
        )
    @action(methods=['get'], detail=False)
    def pending_reports(self, request):
        reports = self.get_queryset()
        serializer = ReportReviewSerializer(reports, many=True)
        return Response(serializer.data)

    @action(methods=['patch'], detail=True)
    def review_report(self, request, pk=None):
        report = self.get_object()
        serializer = self.get_serializer(
            report,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(
            reviewed_by=request.user,
            reviewed_at=timezone.now()
        )
        return Response(serializer.data)



class DashboardView(viewsets.GenericViewSet):
    permission_classes = [IsSuperAdmin]

    @action(methods=['get'], detail=False)
    def overview(self, request):
        today = timezone.localdate()

        start = timezone.make_aware(
            datetime.combine(today, time.min)
        )
        end = timezone.make_aware(
            datetime.combine(today, time.max)
        )

        total_communities = Community.objects.count()

        active_users_today = CreatorUser.objects.filter(
            last_login__range=(start, end)
        ).count()

        return Response({
            'total_communities': total_communities,
            'active_users_today': active_users_today,
        })
    @action(methods=['get'], detail=False)
    def pending_reports(self, request):
        reports = ReportReview.objects.filter(
            status=ReportReview.RepostStatus.PENDING)
        serializer = ReportReviewSerializer(reports, many=True)
        return Response(serializer.data)

    @action(methods=['get'], detail=False)
    def moderated_history(self, request):
        moderate = ModerationAction.objects.select_related(
            'moderator',
            'post',
            'comment',
            'target_user',
        )
        serializer = ModerationActionSerializer(moderate, many=True)
        return Response(serializer.data)
    @action(methods=['get'], detail=False)
    def users(self, request):
        users = CreatorUser.objects.all()
        serializer = CreatorUserSerializer(users, many=True)
        return Response(serializer.data)
    @action(methods=['get'], detail=False)
    def communities(self,request):
        communities = Community.objects.all()
        serializer = CommunitySerializer(communities, many=True)
        return Response(serializer.data)



class ModerationActionViewSet(viewsets.GenericViewSet):
    queryset = ModerationAction.objects.all()
    serializer_class = ModerationActionCreateSerializer
    permission_classes = [IsSuperAdmin]


    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action = serializer.save(moderator=request.user)

        return Response(
            ModerationActionSerializer(action).data,
            status=status.HTTP_201_CREATED
        )