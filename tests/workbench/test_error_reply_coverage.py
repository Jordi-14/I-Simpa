import unittest
from isimpa_workbench.wire_contract import SCHEMA,validate
class ErrorReplyCoverage(unittest.TestCase):
 def test_every_command_operation_has_a_valid_error_envelope(self):
  ops={op for branch in SCHEMA['$defs']['Command']['oneOf'] for op in branch.get('properties',{}).get('op',{}).get('enum',[])}
  for op in ops:
   with self.subTest(op=op):validate({'protocol':'isimpa.workbench/1','kind':'reply','requestId':'test-request','sessionId':'test-session','op':op,'status':'error','error':{'code':'stale_context','message':'Refresh before retrying','issues':[],'retryable':True}},'Reply')
