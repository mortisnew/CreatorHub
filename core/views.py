from rest_framework import serializers
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import _MT_co
from rest_framework.response import Response
from dashboard.models import ModerationAction
from dashboard.models import ReportReview
from .models import (Community, CreatePost, Comment, ReportComment,
                     Like, Membership, ReportPost, MemberStatus,
                     Tag,BookMark)
from .serialiserz import (CommunitySerializer, CreatePostSerializer, ReportPostSerializer, LikeSerializer, \
    MembershipSerializer, ReportCommentSerializer, CommentSerializer,
                          TagSerializer,BookmarkSerializer)
from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone
from permission import *
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

class CommunityViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsOwner]
    queryset = Community.objects.all()
    serializer_class = CommunitySerializer

    @transaction.atomic
    def perform_create(self, serializer):
        community = serializer.save(owner=self.request.user)

        Membership.objects.create(user=self.request.user,
                                  community=community,
                                  role=MemberStatus.ADMIN)


class MembershipViewSet(viewsets.ModelViewSet):
    queryset = Membership.objects.all()
    serializer_class = MembershipSerializer
    permission_classes = [IsAuthenticated, ChangeRole]

    def perform_create(self, serializer):
        serializer.save(
            user=self.request.user,
            role=MemberStatus.MEMBER
        )


    @action(detail=True, methods=['patch'])
    def change_role(self, request, pk=None):
        membership = self.get_object()
        role = request.data.get('role')

        if role not in MemberStatus.values:
            raise serializers.ValidationError({'role': 'invalid role.'})
        membership.role = role
        membership.save(update_fields=['role'])
        return Response(MembershipSerializer(membership).data)



class CommentViewSet(viewsets.ModelViewSet):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer

    def get_permissions(self):
        if self.action == 'destroy':
            classes = [IsAuthenticated, CanDeleteComment]
        elif self.action in ['update', 'partial_update']:
            classes = [IsAuthenticated, IsCommentOwner]
        else:
            classes = [IsAuthenticated]

        return [permission() for permission in classes]

    def perform_create(self, serializer):
        post = serializer.validated_data['post']

        if not is_not_block(self.request.user, post.user):
            raise PermissionDenied('You cannot comment on this post.')

        serializer.save(user=self.request.user)

    def get_queryset(self):
        user = self.request.user

        if self.action == 'destroy':
            return Comment.objects.filter(
                Q(user=user) |
                Q(post__community__owner=user) |
                Q(
                    post__community__memberships__user=user,
                    post__community__memberships__role__in=['admin', 'manager']
                )
            ).distinct()

        return Comment.objects.filter(user=user)

class CreatePostViewSet(viewsets.ModelViewSet):
    queryset = CreatePost.objects.all()
    serializer_class = CreatePostSerializer

    def get_permissions(self):
        if self.action == 'post_approve':
            classes = [IsAuthenticated, CanModerateContent]
        elif self.action == 'destroy':
            classes = [IsAuthenticated, CanDeletePost]
        elif self.action in ['update', 'partial_update']:
            classes = [IsAuthenticated, IsPostOwner]
        else:
            classes = [IsAuthenticated]

        return [permission() for permission in classes]

    def get_queryset(self):
        user = self.request.user

        if self.action in ['pending_posts', 'post_approve']:
            return CreatePost.objects.filter(
                community__required_post_approval=True
            ).filter(
                Q(community__owner=user) |
                Q(
                    community__memberships__user=user,
                    community__memberships__role__in=['admin', 'manager']
                )
            ).distinct()

        if self.action == 'destroy':
            return CreatePost.objects.filter(
                Q(user=user) |
                Q(community__owner=user) |
                Q(
                    community__memberships__user=user,
                    community__memberships__role__in=['admin', 'manager']
                )
            ).distinct()

        return CreatePost.objects.filter(user=user)


    @action(detail=False, methods=['get'])
    def pending_posts(self, request):
        user = self.request.user
        posts = self.get_queryset().filter(
            is_allowed=False,
            community__required_post_approval=True,
        ).filter(
            Q(community__owner=user) |
            Q(community__memberships__user=user,
              community__memberships__role__in=['admin', 'manager'])
        ).distinct()
        return Response(CreatePostSerializer(posts, many=True).data)
    # we need add a reject model and also work with celery ! if post
    # did not approve after N time automatically delete from
    # pending and show it in rejected model
    @action(detail=True, methods=['patch'])
    def post_approve(self, request, pk=None):
        post = self.get_object()
        community = post.community
        post.is_allowed = True
        post.published_at = timezone.now()
        post.save(update_fields=['is_allowed', 'published_at'])

        return Response({'detail': 'Post is approved.'})




    def perform_create(self, serializer):
        community = serializer.validated_data['community']

        is_owner = self.request.user == community.owner

        is_member = Membership.objects.filter(user=self.request.user,
                                              community=community).exists()

        if not is_owner and not is_member:
            raise serializers.ValidationError({'detail': 'You must be a member of this community to post.'})

        serializer.save(
            user=self.request.user,
            is_allowed=not community.required_post_approval,
            published_at=(
                timezone.now()
                if not community.required_post_approval
                else None
            )
        )
    
class ReportPostViewSet(viewsets.ModelViewSet):
    queryset = ReportPost.objects.all()
    serializer_class = ReportPostSerializer
    permission_classes = [IsAuthenticated, ObjectsOwner]

    @transaction.atomic
    def perform_create(self, serializer):
        report = serializer.save(user=self.request.user)

        ReportReview.objects.create(
            post_report=report
        )
        ModerationAction.objects.create(
            moderator=self.request.user,
            post=report,
            action_type=ModerationAction.ActionType.POST_REPORTED,
            description='Post reported by user.'
        )


    def get_queryset(self) -> QuerySet[_MT_co]:
        return self.queryset.filter(user=self.request.user)


class LikeViewSet(viewsets.ModelViewSet):
    queryset = Like.objects.all()
    serializer_class = LikeSerializer

    permission_classes = [IsAuthenticated, ObjectsOwner]

    def perform_create(self, serializer):
        post = serializer.validated_data['post']

        if not is_not_block(self.request.user, post.user):
            raise PermissionDenied('You cannot like this post.')

        serializer.save(user=self.request.user)

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)


class ReportCommentViewSet(viewsets.ModelViewSet):
    queryset = ReportComment.objects.all()
    serializer_class = ReportCommentSerializer
    permission_classes = [IsAuthenticated, ObjectsOwner]

    @transaction.atomic
    def perform_create(self, serializer):
        report = serializer.save(user=self.request.user)

        ReportReview.objects.create(
            comment_report=report
        )
        ModerationAction.objects.create(
            moderator=self.request.user,
            comment=report,
            action_type=ModerationAction.ActionType.COMMENT_REPORTED,
            description='comment reported by user.'
        )

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)


class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticated]


class BookmarkViewSet(viewsets.ModelViewSet):
    queryset = BookMark.objects.all()
    serializer_class = BookmarkSerializer
    permission_classes = [IsAuthenticated, IsObjectOwner]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)