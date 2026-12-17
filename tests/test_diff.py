from reviewbot.diff import commentable_lines


def test_added_and_context_lines_are_commentable():
    diff = """\
diff --git a/A.java b/A.java
--- a/A.java
+++ b/A.java
@@ -10,3 +10,4 @@ class A
 keep
-old
+new
+more
 tail
"""
    assert commentable_lines(diff) == {"A.java": {10, 11, 12, 13}}


def test_deleted_file_has_no_lines():
    diff = """\
diff --git a/A.java b/A.java
--- a/A.java
+++ /dev/null
@@ -1,2 +0,0 @@
-a
-b
"""
    assert commentable_lines(diff) == {}


def test_added_line_starting_with_plus_signs_is_not_a_header():
    diff = """\
diff --git a/a.md b/a.md
--- a/a.md
+++ b/a.md
@@ -0,0 +1,2 @@
+++ b/fake
+second
"""
    assert commentable_lines(diff) == {"a.md": {1, 2}}
