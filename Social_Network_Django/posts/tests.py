import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from ai_services.testing import build_stub_artifacts
from friends.models import FriendRequest

from .models import Comment, Post, PostEmotion, PostReaction

User = get_user_model()
STUB = build_stub_artifacts()
GIF = b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"


@override_settings(AI_ARTIFACTS_DIR=STUB, MEDIA_ROOT=tempfile.mkdtemp())
class PostBase(TestCase):
    def setUp(self):
        mk = lambda n: User.objects.create_user(n, f"{n}@x.com", "pw", first_name=n.title())
        self.a, self.b, self.c = mk("anna"), mk("ben"), mk("cara")
        FriendRequest.objects.create(sender=self.a, receiver=self.b, status="Accepted")   # a <-> b friends; c is a stranger

    def post_as(self, user, text="so happy and excited but also scared and terrified", follow=False, **extra):
        self.client.force_login(user)
        return self.client.post(reverse("posts:create"), {"post_content": text, **extra}, follow=follow)


class PostCreationTests(PostBase):
    def test_post_saved_with_multi_label_emotions_and_cyberbullying_result(self):
        self.post_as(self.a)
        p = Post.objects.get()
        labels = set(p.emotions.values_list("emotion_label", flat=True))
        self.assertTrue({"joy", "fear"} <= labels, labels)
        self.assertEqual(p.cyberbullying_status, "Safe"); self.assertIsNotNone(p.cyberbullying_score)

    def test_abusive_post_is_flagged_not_deleted(self):
        self.post_as(self.a, "you are stupid and ugly loser")
        p = Post.objects.get(); self.assertEqual(p.cyberbullying_status, "Flagged"); self.assertGreaterEqual(p.cyberbullying_score, 0.5)

    def test_empty_and_too_long_posts_rejected(self):
        self.post_as(self.a, "   "); self.post_as(self.a, "x" * 2001)
        self.assertEqual(Post.objects.count(), 0)

    def test_post_with_image(self):
        self.post_as(self.a, "happy day", image=SimpleUploadedFile("p.gif", GIF, content_type="image/gif"))
        self.assertTrue(Post.objects.get().image)

    def test_invalid_image_rejected(self):
        self.post_as(self.a, "happy day", image=SimpleUploadedFile("p.gif", b"not an image", content_type="image/gif"))
        self.assertEqual(Post.objects.count(), 0)

    def test_post_not_saved_when_models_unavailable(self):
        with override_settings(AI_ARTIFACTS_DIR=Path(tempfile.mkdtemp())):
            r = self.post_as(self.a, "hello there", follow=True)
        self.assertEqual(Post.objects.count(), 0)
        self.assertContains(r, "AI analysis is unavailable")

    def test_requires_login_and_post_method(self):
        self.client.logout()
        self.assertEqual(self.client.post(reverse("posts:create"), {"post_content": "hi"}).status_code, 302)
        self.client.force_login(self.a); self.assertEqual(self.client.get(reverse("posts:create")).status_code, 405)

    def test_deactivated_user_cannot_post(self):
        self.client.force_login(self.a); self.a.is_active = False; self.a.save()
        self.client.post(reverse("posts:create"), {"post_content": "happy"})
        self.assertEqual(Post.objects.count(), 0)


class FeedAccessTests(PostBase):
    def setUp(self):
        super().setUp()
        for u, t in ((self.a, "anna post happy"), (self.b, "ben post happy"), (self.c, "cara post happy")):
            self.post_as(u, t)

    def feed_texts(self, user, tab="all"):
        self.client.force_login(user)
        return [p.post_content for p in self.client.get(reverse("posts:feed"), {"tab": tab}).context["page"].object_list]

    def test_feed_shows_own_and_friends_only_newest_first(self):
        self.assertEqual(self.feed_texts(self.a), ["ben post happy", "anna post happy"])
        self.assertEqual(self.feed_texts(self.b), ["ben post happy", "anna post happy"])   # friendship is mutual
        self.assertEqual(self.feed_texts(self.c), ["cara post happy"])

    def test_tabs(self):
        self.assertEqual(self.feed_texts(self.a, "mine"), ["anna post happy"])
        self.assertEqual(self.feed_texts(self.a, "friends"), ["ben post happy"])

    def test_stranger_cannot_open_comment_or_react(self):
        pid = Post.objects.get(user=self.a).pk
        self.client.force_login(self.c)
        self.assertEqual(self.client.get(reverse("posts:detail", args=[pid])).status_code, 404)
        self.assertEqual(self.client.post(reverse("posts:comment", args=[pid]), {"comment_text": "great"}).status_code, 404)
        self.assertEqual(self.client.post(reverse("posts:react", args=[pid]), {"reaction_type": "Like"}).status_code, 404)
        self.assertEqual(Comment.objects.count() + PostReaction.objects.count(), 0)

    def test_delete_only_own_post(self):
        pid = Post.objects.get(user=self.a).pk
        self.client.force_login(self.b); self.assertEqual(self.client.post(reverse("posts:delete", args=[pid])).status_code, 404)
        self.assertTrue(Post.objects.filter(pk=pid).exists())
        self.client.force_login(self.a); self.client.post(reverse("posts:delete", args=[pid]))
        self.assertFalse(Post.objects.filter(pk=pid).exists())


class ReactionTests(PostBase):
    def setUp(self):
        super().setUp(); self.post_as(self.a, "happy"); self.pid = Post.objects.get().pk

    def react(self, user, t):
        self.client.force_login(user); return self.client.post(reverse("posts:react", args=[self.pid]), {"reaction_type": t})

    def test_like_dislike_change_remove_one_active_reaction(self):
        self.react(self.b, "Like"); self.assertEqual(PostReaction.objects.filter(user=self.b).count(), 1)
        self.react(self.b, "Dislike"); r = PostReaction.objects.get(user=self.b); self.assertEqual(r.reaction_type, "Dislike")
        self.react(self.b, "Dislike"); self.assertFalse(PostReaction.objects.filter(user=self.b).exists())

    def test_counts_shown(self):
        self.react(self.a, "Like"); self.react(self.b, "Like")
        self.client.force_login(self.a)
        p = self.client.get(reverse("posts:feed")).context["page"].object_list[0]
        self.assertEqual((p.like_count, p.dislike_count, p.my_reaction), (2, 0, "Like"))

    def test_invalid_reaction_ignored(self):
        self.react(self.b, "Love"); self.assertEqual(PostReaction.objects.count(), 0)


class CommentTests(PostBase):
    def setUp(self):
        super().setUp(); self.post_as(self.a, "happy"); self.pid = Post.objects.get().pk

    def comment(self, user, text):
        self.client.force_login(user); return self.client.post(reverse("posts:comment", args=[self.pid]), {"comment_text": text})

    def test_comment_sentiment_predicted_and_stored(self):
        self.comment(self.b, "i love this great wonderful thing")
        self.comment(self.b, "awful terrible hate this")
        self.comment(self.a, "it is a table on the floor")
        labels = dict(Comment.objects.values_list("comment_text", "sentiment_label"))
        self.assertEqual(sorted(labels.values()), ["Negative", "Neutral", "Positive"])
        self.assertTrue(all(0 < c.sentiment_score <= 1 for c in Comment.objects.all()))

    def test_sentiment_chart_counts_come_from_stored_labels(self):
        for t in ("i love this great wonderful thing", "great amazing love", "lovely brilliant good", "awful terrible hate this", "it is a table on the floor", "the meeting is at noon"):
            self.comment(self.b, t)
        # expected: 3 positive, 1 negative, 2 neutral
        self.client.force_login(self.a)
        r = self.client.get(reverse("posts:feed"))
        p = r.context["page"].object_list[0]
        self.assertEqual(p.sentiment_counts, {"Positive": 3, "Negative": 1, "Neutral": 2}); self.assertEqual(p.chart_data, [3, 1, 2])
        self.assertContains(r, 'data-counts="[3,1,2]"')

    def test_chart_updates_after_new_comment(self):
        self.comment(self.b, "great amazing love")
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(reverse("posts:feed")).context["page"].object_list[0].chart_data, [1, 0, 0])
        self.comment(self.b, "awful terrible hate this")
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(reverse("posts:feed")).context["page"].object_list[0].chart_data, [1, 1, 0])

    def test_no_comments_shows_message_not_chart(self):
        self.client.force_login(self.a)
        r = self.client.get(reverse("posts:feed"))
        self.assertContains(r, "sentiment data unavailable"); self.assertNotContains(r, "sentiment-chart")

    def test_validation_and_unavailable_model(self):
        self.comment(self.b, "   "); self.comment(self.b, "x" * 501)
        self.assertEqual(Comment.objects.count(), 0)
        with override_settings(AI_ARTIFACTS_DIR=Path(tempfile.mkdtemp())):
            self.comment(self.b, "nice")
        self.assertEqual(Comment.objects.count(), 0)

    def test_delete_only_own_comment(self):
        self.comment(self.b, "great amazing love"); cid = Comment.objects.get().pk
        self.client.force_login(self.a); self.assertEqual(self.client.post(reverse("posts:delete_comment", args=[cid])).status_code, 404)
        self.client.force_login(self.b); self.client.post(reverse("posts:delete_comment", args=[cid]))
        self.assertEqual(Comment.objects.count(), 0)

    def test_sentiment_model_not_used_for_cyberbullying_field(self):
        # a negative comment must not affect any post moderation field
        self.comment(self.b, "awful terrible hate this")
        self.assertEqual(Post.objects.get().cyberbullying_status, "Safe")
