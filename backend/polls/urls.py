from rest_framework.routers import DefaultRouter

from polls.views import PollViewSet

router = DefaultRouter()
router.register('polls', PollViewSet, basename='polls')

urlpatterns = router.urls
