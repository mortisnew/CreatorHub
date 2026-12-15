from rest_framework.permissions import BasePermission, SAFE_METHODS
from accounts.models import CreatorUser,Blocklist
from core.models import (Community, Comment, CreatePost, Membership,
                         Like,BookMark,ReportPost,ReportComment)
from django.db.models import Q

def is_owner(user, community):
    return community.owner.id == user.id

def is_manager(user, community):
    return Membership.objects.filter(
        user=user,
        community=community,
        role = 'manager').exists()

def is_admin(user, community):
    return Membership.objects.filter(
        user=user,
        community=community,
        role = 'admin').exists()

def is_member(user, community):
    return Membership.objects.filter(
        user=user,
        community=community,
        role = 'member').exists()

def is_post_author(user, post):
    return post.user.id == user.id

def is_comment_author(user, comment):
    return comment.user.id == user.id

def is_object_owner(user,obj):
    return user.id == obj.user_id

def is_not_block(user,other_user):
    return not Blocklist.objects.filter(
        Q(blocker=user, blocked=other_user) |
        Q(blocker=other_user, blocked=user)
    ).exists()

def get_community(obj):
    if isinstance(obj, Community):
        return obj

    if isinstance(obj, CreatePost):
        return obj.community

    if isinstance(obj, Comment):
        return obj.post.community

    if isinstance(obj, Like):
        return obj.post.community

    if isinstance(obj, BookMark):
        return obj.post.community

    if isinstance(obj, ReportPost):
        return obj.post.community

    if isinstance(obj, ReportComment):
        return obj.comment.post.community

class IsOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return is_owner(request.user, obj)

class CanModerateContent(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True


        community = get_community(obj)


        return (
            is_owner(request.user, community) or
            is_manager(request.user, community) or
            is_admin(request.user, community)
        )

class OnlyAdmins(BasePermission):

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return (is_admin(request.user, obj) or
                is_owner(request.user, obj))

class IsCommunityMember(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return (is_member(request.user, obj) or
                is_owner(request.user, obj) or
                is_admin(request.user, obj) or
                is_manager(request.user, obj))

class CanDeletePost(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        community = obj.community
        return (is_post_author(request.user, obj) or
                is_owner(request.user, community) or
                is_manager(request.user, community) or
                is_admin(request.user, community))


class CanDeleteComment(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        community = obj.post.community
        return (is_comment_author(request.user, obj) or
                is_admin(request.user, community) or
                is_owner(request.user, community) or
                is_manager(request.user, community))


class ObjectsOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        community = get_community(obj)
        return (is_object_owner(request.user, obj) or
                is_owner(request.user, community) or
                is_manager(request.user, community) or
                is_admin(request.user, community))


class ChangeRole(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return is_owner(request.user, obj.community)


class IsUserBlocked(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return is_not_block(request.user, obj.user)

class IsCommentOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return is_comment_author(request.user, obj)

class IsPostOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return is_post_author(request.user, obj)


class IsObjectOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return is_object_owner(request.user, obj)



class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.is_superuser
        )