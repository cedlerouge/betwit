from rest_framework import serializers

from .models import Circle, JoinRequest, Membership


class MemberSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="user_id")
    username = serializers.CharField(source="user.username")

    class Meta:
        model = Membership
        fields = ["id", "username", "joined_at"]


class CircleSerializer(serializers.ModelSerializer):
    """Le code d'invitation n'est montré qu'au propriétaire."""

    owner = serializers.CharField(source="owner.username", read_only=True)
    is_owner = serializers.SerializerMethodField()
    members = MemberSerializer(source="memberships", many=True, read_only=True)

    class Meta:
        model = Circle
        fields = ["id", "name", "owner", "is_owner", "invite_code", "members"]
        read_only_fields = ["invite_code"]

    def get_is_owner(self, circle):
        return circle.owner_id == self.context["request"].user.pk

    def to_representation(self, circle):
        data = super().to_representation(circle)
        if not data["is_owner"]:
            del data["invite_code"]
        return data


class JoinRequestSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username")

    class Meta:
        model = JoinRequest
        fields = ["id", "username", "created_at"]
