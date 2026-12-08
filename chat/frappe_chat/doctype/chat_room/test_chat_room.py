# Copyright (c) 2021, codescientist703 and Contributors
# See license.txt

import frappe
from frappe.tests.utils import FrappeTestCase

from chat import hooks
from chat.api import room as room_api
from chat.utils import is_user_allowed_in_room


def make_room(members, type="Group"):
	return frappe.get_doc({"doctype": "Chat Room", "room_name": "r", "members": members, "type": type}).insert(ignore_permissions=True)


class TestChatRoom(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def test_membership_is_an_exact_email_match(self):
		theirs = make_room("ba@x.test, c@x.test")
		mine = make_room("a@x.test, c@x.test")
		frappe.set_user("Administrator")
		self.assertFalse(is_user_allowed_in_room(theirs.name, "a@x.test"))
		self.assertTrue(is_user_allowed_in_room(mine.name, "a@x.test"))
		names = [r["name"] for r in room_api.get("a@x.test")]
		self.assertIn(mine.name, names)
		self.assertNotIn(theirs.name, names)

	def test_direct_room_check_does_not_match_a_longer_email(self):
		make_room("ba@x.test, c@x.test", type="Direct")
		frappe.flags.mute_messages = True
		room_api.create_private("d", str(["a@x.test", "c@x.test"]), "Direct")  # was refused as "already exists"
		frappe.flags.mute_messages = False
		self.assertEqual(frappe.db.count("Chat Room", {"type": "Direct", "members": ["like", "%a@x.test%"]}), 2)

	def test_widget_is_not_loaded_on_every_page(self):
		for hook in ("app_include_js", "app_include_css", "web_include_js", "web_include_css"):
			self.assertFalse(getattr(hooks, hook, None), hook)

	def test_message_room_is_indexed(self):
		self.assertTrue(frappe.db.sql("show index from `tabChat Message` where Column_name='room'"))
