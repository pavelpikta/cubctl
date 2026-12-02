"""Hand-written typed methods, one mixin per endpoint category."""

from .bookmarks import BookmarksMixin
from .card import CardMixin
from .collections import CollectionsMixin
from .device import DeviceMixin
from .notice import NoticeMixin
from .notifications import NotificationsMixin
from .profiles import ProfilesMixin
from .reactions import ReactionsMixin
from .timeline import TimelineMixin
from .users import UsersMixin

__all__ = ["BookmarksMixin", "CardMixin", "CollectionsMixin", "DeviceMixin", "NoticeMixin", "NotificationsMixin", "ProfilesMixin", "ReactionsMixin", "TimelineMixin", "UsersMixin"]
