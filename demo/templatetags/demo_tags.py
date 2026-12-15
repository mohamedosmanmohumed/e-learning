from django import template

from demo import models

register = template.Library()


@register.filter
def is_developer(user):
    """
    Check if user has developer role
    """
    if not user or not user.is_authenticated:
        return False
    return user.groups.filter(name='Developers').exists()


@register.filter
def can_manage_courses(user):
    """
    Check if user can manage courses (developers or superusers/owner)
    """
    if not user or not user.is_authenticated:
        return False
    return user.groups.filter(name='Developers').exists() or user.is_superuser


@register.filter
def is_staff_member(user):
    """Staff role (payment reviewer, not admin/developer)"""
    return bool(user) and models.is_staff_member(user)


@register.filter
def can_review_payments(user):
    """Admins and staff can approve/reject purchase requests"""
    return bool(user) and models.can_review_payments(user)


@register.filter
def has_free_access(user):
    """Admin, developer and staff can open every course for free"""
    return bool(user) and models.has_free_access(user)


@register.filter
def user_role(user):
    return models.user_role(user) if user else None


@register.filter
def get_item(dictionary, key):
    """
    Get an item from a dictionary by key
    Usage: {{ my_dict|get_item:key }}
    """
    if dictionary is None:
        return None
    return dictionary.get(key)
