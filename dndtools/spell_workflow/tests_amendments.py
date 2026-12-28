"""Existing PT amendments: real canonical approval, snapshots and runtime rollback."""
from copy import deepcopy
from datetime import timedelta
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone
from dnd.editorial import approve, source_digest
from dnd.models import EditorialProposal, PublishedTranslation
from . import service
from .models import TranslationWorkItem
from .tests import Fixture

class AmendmentTests(Fixture, TestCase):
    def setUp(self):
        super().setUp()
        self.old = PublishedTranslation.objects.create(resource='Spell',target_pk=self.spell.pk,locale='pt-br',
            payload={'name':'Nome anterior','description':'Causa 1d6 de dano de fogo.','page':26,'editorial_extra':{'preserve':['exact',3]}},
            source_digest=source_digest(self.spell,translation=True),author=self.actor,reviewer=self.actor)
        self.original=service.translation_snapshot(self.spell)
        self.manifest='a'*64

    def reserve_update(self, **overrides):
        args={'expected_source_snapshot_sha256':service.digest(service.source_snapshot(self.spell)),
              'expected_translation_snapshot_sha256':service.digest(service.translation_snapshot(self.spell)),
              'amendment_sha256':self.manifest,'candidate_digest':service.digest(self.payload),
              'reason':'Independent PDF correction with exact before and after.'}
        args.update(overrides)
        return service.reserve_amendment(self.spell.pk,self.actor,**args)

    def evidence(self,r):
        return {'unresolved':[], 'fields':{k:{'comparison':'match','pdf_page':1,'printed_page':1,'source_file_digest':'0'*64} for k in self.payload},
            'review':{'verdict':'pass','checks':sorted(service.CHECKS),'translator_run':'fictional-author','reviewer_run':'fictional-independent',
            'source_digest':service.digest(r['snapshot']['source']),'candidate_digest':service.digest(self.payload),
            'amendment_sha256':self.manifest,'before_translation_sha256':service.digest(r['snapshot']['translation'])}}

    def reviewed(self):
        r=self.reserve_update();service.review(self.spell.pk,self.actor,r['claim'],self.payload,self.evidence(r));return r

    def entry(self,r):
        runtime=self.runtime();self.old.refresh_from_db()
        entry=runtime['record'](self.spell,self.old)
        entry.update(payload=self.payload,review_note='Independent amendment test',work_claim=r['claim'])
        return runtime,entry

    def test_canonical_update_preserves_optional_metadata_and_audit(self):
        r=self.reviewed();p=self.proposal();approve(p,self.actor,work_claim=r['claim'])
        self.old.refresh_from_db();item=TranslationWorkItem.objects.get();p.refresh_from_db()
        self.assertEqual(self.old.payload,{**self.payload,'page':26,'editorial_extra':{'preserve':['exact',3]}})
        self.assertEqual(item.result['amendment_audit']['before_translation'],self.original)
        self.assertEqual(item.result['amendment_audit']['after_translation'],service.translation_snapshot(self.spell))
        self.assertIn('[Spell amendment audit]',p.review_note)
        self.assertEqual(item.state,'published')

    def test_runtime_commit_retry_and_exact_rollback(self):
        r=self.reviewed();runtime,entry=self.entry(r);before=runtime['preview']([entry])
        first=runtime['publish']({'batch_id':'amendment-qa','entries':[entry]})
        second=runtime['publish']({'batch_id':'amendment-qa','entries':[entry]})
        self.assertTrue(second['records'][0]['unchanged']);self.assertEqual(EditorialProposal.objects.count(),1)
        data={'before':before,'receipt':first,'work_claims':{str(self.spell.pk):r['claim']}}
        runtime['restore'](data);runtime['restore'](data)
        self.assertEqual(service.translation_snapshot(self.spell),self.original)
        self.assertEqual(TranslationWorkItem.objects.get().state,'restored')

    def test_missing_lane_still_refuses_existing(self):
        with self.assertRaises(ValidationError):service.reserve(self.spell.pk,self.actor)
        with self.assertRaises(ValidationError):service.reserve(self.spell.pk,self.actor,lane=service.AMENDMENT_LANE)

    def test_amendment_refuses_missing_translation(self):
        self.old.delete()
        with self.assertRaises(ValidationError):self.reserve_update()

    def test_owner_activation_and_protection_required(self):
        ordinary=User.objects.create_user('ordinary','ordinary@example.test','fictional')
        with self.assertRaises(PermissionError):service.reserve_amendment(self.spell.pk,ordinary,expected_source_snapshot_sha256='a'*64,expected_translation_snapshot_sha256='a'*64,amendment_sha256='a'*64,candidate_digest='a'*64,reason='QA')
        with override_settings(SPELL_TRANSLATION_WORKFLOW_ENABLED=False):
            with self.assertRaises(ValidationError):self.reserve_update()
        from unittest.mock import patch
        with patch.object(service,'PROTECTED_IDS',{self.spell.pk}):
            with self.assertRaises(ValidationError):self.reserve_update()

    def test_reservation_requires_exact_source_and_pt(self):
        for key in ['expected_source_snapshot_sha256','expected_translation_snapshot_sha256']:
            with self.subTest(key=key),self.assertRaises(ValidationError):self.reserve_update(**{key:'b'*64})
        self.assertFalse(TranslationWorkItem.objects.exists())

    def test_noop_without_stale_binding_rejected(self):
        self.payload={k:self.old.payload[k] for k in self.payload}
        with self.assertRaises(ValidationError):self.reserve_update()

    def test_review_bound_to_all_three_fingerprints(self):
        r=self.reserve_update()
        for key in ['amendment_sha256','before_translation_sha256','candidate_digest','source_digest']:
            e=self.evidence(r);e['review'][key]='b'*64
            with self.subTest(key=key),self.assertRaises(ValidationError):service.review(self.spell.pk,self.actor,r['claim'],self.payload,e)
        self.assertEqual(TranslationWorkItem.objects.get().state,'reserved')

    def test_review_requires_independent_author(self):
        r=self.reserve_update();e=self.evidence(r);e['review']['reviewer_run']=e['review']['translator_run']
        with self.assertRaises(ValidationError):service.review(self.spell.pk,self.actor,r['claim'],self.payload,e)

    def test_pt_mutation_after_reserve_rejected(self):
        r=self.reserve_update();self.old.payload['page']=99;self.old.save(update_fields=['payload'])
        with self.assertRaises(ValidationError):service.review(self.spell.pk,self.actor,r['claim'],self.payload,self.evidence(r))

    def test_metadata_mutation_after_review_rejected(self):
        r=self.reviewed();self.spell.material_component=True;self.spell.save()
        with self.assertRaises(ValidationError):approve(self.proposal(),self.actor,work_claim=r['claim'])
        self.assertEqual(service.translation_snapshot(self.spell),self.original)

    def test_changed_candidate_after_review_rejected(self):
        r=self.reviewed();p=self.proposal(payload={**self.payload,'name':'Outro nome'})
        with self.assertRaises(ValidationError):approve(p,self.actor,work_claim=r['claim'])
        self.assertEqual(service.translation_snapshot(self.spell),self.original)

    def test_expired_superseded_and_parallel_reservation_fenced(self):
        r=self.reserve_update()
        with self.assertRaises(ValidationError):self.reserve_update()
        TranslationWorkItem.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        newer=self.reserve_update();self.assertGreater(newer['claim']['generation'],r['claim']['generation'])
        with self.assertRaises(ValidationError):service.review(self.spell.pk,self.actor,r['claim'],self.payload,self.evidence(r))

    def test_stale_previous_source_digest_is_explicitly_bound(self):
        self.spell.description='Deals 1d6 fire damage. Corrected original.';self.spell.save()
        r=self.reviewed();self.assertNotEqual(r['snapshot']['translation']['source_digest'],r['snapshot']['source']['source_digest'])
        approve(self.proposal(),self.actor,work_claim=r['claim']);self.old.refresh_from_db()
        self.assertEqual(self.old.source_digest,source_digest(self.spell,translation=True))
        self.assertEqual(TranslationWorkItem.objects.get().result['amendment_audit']['before_translation'],self.original)

    def test_identical_external_write_is_not_own_success(self):
        r=self.reviewed();runtime,entry=self.entry(r)
        self.old.payload.update(self.payload);self.old.save(update_fields=['payload'])
        with self.assertRaises(ValidationError):runtime['publish']({'batch_id':'false-replay','entries':[entry]})
        self.assertFalse(EditorialProposal.objects.exists())

    def test_rollback_cannot_restore_forged_before(self):
        r=self.reviewed();runtime,entry=self.entry(r);before=runtime['preview']([entry]);receipt=runtime['publish']({'batch_id':'rollback-qa','entries':[entry]})
        before['before'][0]['translation']['payload']['page']=99
        with self.assertRaises(ValidationError):runtime['restore']({'before':before,'receipt':receipt,'work_claims':{str(self.spell.pk):r['claim']}})
        self.old.refresh_from_db();self.assertEqual(self.old.payload['name'],self.payload['name'])

    def test_rollback_refuses_external_edit(self):
        r=self.reviewed();runtime,entry=self.entry(r);before=runtime['preview']([entry]);receipt=runtime['publish']({'batch_id':'rollback-qa','entries':[entry]})
        self.old.refresh_from_db();self.old.payload['page']=88;self.old.save(update_fields=['payload'])
        with self.assertRaises(ValidationError):runtime['restore']({'before':before,'receipt':receipt,'work_claims':{str(self.spell.pk):r['claim']}})


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.db import close_old_connections
from django.test import TransactionTestCase

class AmendmentConcurrencyTests(Fixture, TransactionTestCase):
    def setUp(self):
        super().setUp()
        self.old=PublishedTranslation.objects.create(resource='Spell',target_pk=self.spell.pk,locale='pt-br',payload={'name':'Anterior','description':'Causa 1d6 de dano de fogo.','page':26},source_digest=source_digest(self.spell,translation=True),author=self.actor,reviewer=self.actor)
        self.manifest='a'*64
        self.args={'expected_source_snapshot_sha256':service.digest(service.source_snapshot(self.spell)),'expected_translation_snapshot_sha256':service.digest(service.translation_snapshot(self.spell)),'amendment_sha256':'a'*64,'candidate_digest':service.digest(self.payload),'reason':'Concurrent amendment QA'}

    def test_two_real_connections_only_one_reservation(self):
        barrier=Barrier(2)
        def run():
            close_old_connections()
            try:
                actor=User.objects.get(pk=self.actor.pk);barrier.wait(timeout=10)
                try:service.reserve_amendment(self.spell.pk,actor,**self.args);return 'reserved'
                except ValidationError:return 'rejected'
            finally:close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            a=pool.submit(run);b=pool.submit(run);results=[a.result(timeout=30),b.result(timeout=30)]
        self.assertCountEqual(results,['reserved','rejected'])
        self.assertEqual(TranslationWorkItem.objects.count(),1)

    def test_preview_runs_without_outer_transaction_and_does_not_mutate(self):
        r=service.reserve_amendment(self.spell.pk,self.actor,**self.args)
        evidence=AmendmentTests.evidence(self,r)
        service.review(self.spell.pk,self.actor,r['claim'],self.payload,evidence)
        runtime=self.runtime();entry=runtime['record'](self.spell,self.old);entry.update(payload=self.payload,review_note='QA',work_claim=r['claim'])
        before=service.translation_snapshot(self.spell)
        runtime['preview']([entry])
        self.assertEqual(service.translation_snapshot(self.spell),before)
        self.assertFalse(EditorialProposal.objects.exists())
