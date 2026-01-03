from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from notifications.models import Notification

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_notifications(request):
    unread = Notification.objects.filter(recipient=request.user, is_read=False)
    recent = Notification.objects.filter(recipient=request.user).order_by("-created_at")[:20]
    data = [
        {
            "id": n.id,
            "message": n.message,
            "url": n.url,
            "type": n.type,
            "created_at": n.created_at.isoformat(),
            "is_read": n.is_read,
        }
        for n in recent
    ]
    return Response({
        "unread_count": unread.count(),
        "notifications": data,
    }, status=status.HTTP_200_OK)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def clear_notifications(request):
    # Delete all notifications for the user (not just mark as read)
    Notification.objects.filter(recipient=request.user).delete()
    return Response({"message": "All notifications cleared"}, status=status.HTTP_200_OK)
