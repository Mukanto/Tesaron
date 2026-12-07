"""A1 and A2 (PREREG_v0.6 section 7, 8 step 10): the 1,473 confirmatory seeds (193 + the 1,280 perm pairs) and the salt digest.

The expected values are tabulated from an independent tool: the pre-images were hashed with `sha256sum` and the seeds computed
by hand from the first 16 hexadecimal characters (h mod 10^9 + 2*10^9); the salt digests with `sha256sum` over the decoded bytes.
"""

import unittest
from unittest import mock

from audit.v06.confirm import salt as SALT
from audit.v06.confirm import seeds as S

CORE = "0123456789abcdef" * 4
SALT_HEX = "fedcba9876543210" * 4

# (role, index, k): (pre-image text built by hand, sha256sum first 16 hex characters, seed)
KNOWN = [
    ("world", 0, 0, "e6717efc13eb1ffb", 2222764027),
    ("world", 63, 0, "fd8200bebc70cea8", 2773448872),
    ("encoding", 0, 0, "165fc11426657cec", 2909618924),
    ("split", 17, 0, "3d267acd86e92e66", 2578922086),
    ("bootstrap", 0, 0, "55025963d2dd6b5d", 2451656541),
    ("world", 5, 1, "ab731828cd37e2e0", 2328152800),
    ("perm", 0, 0, "60e2c9f6b59cfdf9", 2823792633),
    ("perm", 107, 0, "01e76e7a6161a709", 2556944649),
    ("perm", 1279, 0, "b087a3f5ca42ce90", 2586946192),
]


class PreimageTests(unittest.TestCase):
    def test_the_pre_image_is_fixed_character_by_character(self):
        self.assertEqual(S.preimage(CORE, SALT_HEX, "world", 0), CORE + "|" + SALT_HEX + "|" + "world" + "|" + "0")
        self.assertEqual(S.preimage(CORE, SALT_HEX, "split", 17), CORE + "|" + SALT_HEX + "|split|17")
        self.assertEqual(S.preimage(CORE, SALT_HEX, "world", 5, 1), CORE + "|" + SALT_HEX + "|world|5|1")
        self.assertEqual(S.preimage(CORE, SALT_HEX, "bootstrap", 0, 12), CORE + "|" + SALT_HEX + "|bootstrap|0|12")
        text = S.preimage(CORE, SALT_HEX, "encoding", 3)
        self.assertEqual(text.count("|"), 3)
        self.assertEqual(len(text), 64 + 1 + 64 + 1 + len("encoding") + 1 + 1)
        self.assertNotIn(" ", text)
        self.assertNotIn("\n", text)
        self.assertEqual(text, text.lower())

    def test_k_zero_has_no_suffix_and_the_index_has_no_leading_zeros(self):
        self.assertTrue(S.preimage(CORE, SALT_HEX, "world", 7).endswith("|world|7"))
        self.assertTrue(S.preimage(CORE, SALT_HEX, "world", 60).endswith("|world|60"))

    def test_bad_inputs_are_refused(self):
        for core in (CORE.upper(), CORE[:-1], CORE + "0", "g" * 64, 5, None):
            with self.assertRaises(ValueError):
                S.preimage(core, SALT_HEX, "world", 0)
            with self.assertRaises(ValueError):
                S.derive_all(core, SALT_HEX)
        for salt in (SALT_HEX.upper(), SALT_HEX[:-2], "xyz", 7):
            with self.assertRaises(ValueError):
                S.preimage(CORE, salt, "world", 0)
        for role, i, k in (("worlds", 0, 0), ("world", -1, 0), ("world", True, 0), ("world", 1.0, 0), ("world", 0, -1)):
            with self.assertRaises(ValueError):
                S.preimage(CORE, SALT_HEX, role, i, k)


class KnownSeedTests(unittest.TestCase):
    def test_known_seeds_from_the_external_hash(self):
        for role, i, k, first16, seed in KNOWN:
            text = S.preimage(CORE, SALT_HEX, role, i, k)
            self.assertEqual(S.seed_from_text(text), seed, (role, i, k))
            # the arithmetic of the formula, by hand from the tabulated hash
            self.assertEqual(2_000_000_000 + int(first16, 16) % 1_000_000_000, seed)

    def test_byte_order_is_big_endian_and_the_modulo_and_offset(self):
        # a stub digest of known bytes: 00 00 00 00 3b 9a ca 01 ... -> big-endian 0x3b9aca01 = 1,000,000,001 -> mod 1e9 = 1
        class Stub:
            def digest(self):
                return bytes([0, 0, 0, 0, 0x3B, 0x9A, 0xCA, 0x01]) + bytes(24)

        with mock.patch.object(S.hashlib, "sha256", return_value=Stub()):
            self.assertEqual(S.seed_from_text("anything"), 2_000_000_001)

        class First(Stub):  # the first byte is the most significant one: 2^56 = 72,057,594,037,927,936; only 8 bytes count
            def digest(self):
                return bytes([1, 0, 0, 0, 0, 0, 0, 0]) + bytes([255] * 24)

        with mock.patch.object(S.hashlib, "sha256", return_value=First()):
            self.assertEqual(S.seed_from_text("x"), 2_037_927_936)

        class Last(Stub):  # the eighth byte is the least significant one
            def digest(self):
                return bytes([0, 0, 0, 0, 0, 0, 0, 1]) + bytes([255] * 24)

        with mock.patch.object(S.hashlib, "sha256", return_value=Last()):
            self.assertEqual(S.seed_from_text("x"), 2_000_000_001)

    def test_there_are_1473_distinct_seeds_in_the_range_in_the_fixed_order(self):
        recs = S.derive_all(CORE, SALT_HEX)
        self.assertEqual(len(recs), 1473)
        self.assertEqual([(r.role, r.index) for r in recs],
                         [("world", i) for i in range(64)] + [("encoding", i) for i in range(64)]
                         + [("split", i) for i in range(64)] + [("bootstrap", 0)] + [("perm", j) for j in range(1280)])
        self.assertEqual(len({r.seed for r in recs}), 1473)
        self.assertTrue(all(2_000_000_000 <= r.seed <= 2_999_999_999 for r in recs))
        for role, i, k, _, seed in KNOWN:
            if k == 0:
                rec = next(r for r in recs if (r.role, r.index) == (role, i))
                self.assertEqual((rec.k, rec.seed), (0, seed))
        self.assertEqual((recs[192].role, recs[192].index), ("bootstrap", 0))  # the bootstrap pair is still the 193rd
        self.assertEqual((recs[193].role, recs[193].index, recs[-1].role, recs[-1].index), ("perm", 0, "perm", 1279))

    def test_the_first_193_entries_are_those_of_the_original_derivation(self):
        """An independent re-implementation of the phase-1 derivation (193 pairs, the same collision loop; hashlib only) against
        `derive_all()[:193]`: (role, index, k, seed) identical, so adding the perm pairs changed no earlier seed."""
        import hashlib

        accepted, expected = set(), []
        for role, i in ([("world", i) for i in range(64)] + [("encoding", i) for i in range(64)] + [("split", i) for i in range(64)]
                        + [("bootstrap", 0)]):
            k = 0
            while True:
                text = f"{CORE}|{SALT_HEX}|{role}|{i}" + (f"|{k}" if k else "")
                seed = 2_000_000_000 + int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big") % 1_000_000_000
                if seed not in accepted:
                    break
                k += 1
            accepted.add(seed)
            expected.append((role, i, k, seed))
        got = [(r.role, r.index, r.k, r.seed) for r in S.derive_all(CORE, SALT_HEX)[:193]]
        self.assertEqual(got, expected)

    def test_the_perm_index_is_20_i_plus_p_and_the_pre_image_is_the_same_formula(self):
        self.assertEqual(S.preimage(CORE, SALT_HEX, "perm", 20 * 5 + 7), CORE + "|" + SALT_HEX + "|perm|107")
        self.assertEqual((S.PERM_PER_ATTEMPT, S.N_PERM, S.N_BASE, S.N_SEEDS), (20, 1280, 193, 1473))

    def test_the_table_view(self):
        table = S.SeedTable.from_salt(CORE, SALT_HEX)
        self.assertEqual(table.world(0), 2222764027)
        self.assertEqual(table.world(63), 2773448872)
        self.assertEqual(table.encoding(0), 2909618924)
        self.assertEqual(table.split(17), 2578922086)
        self.assertEqual(table.bootstrap, 2451656541)
        self.assertEqual(table.seed("perm", 107), 2556944649)
        with self.assertRaises(ValueError):
            S.SeedTable(S.derive_all(CORE, SALT_HEX)[:-1])
        with self.assertRaises(ValueError):
            S.SeedTable(S.derive_all(CORE, SALT_HEX)[:193])  # the old 193-pair table is no longer a seed table

    def test_the_seeder_of_t2_s_serves_the_perm_seeds_and_refuses_everything_else(self):
        table = S.SeedTable.from_salt(CORE, SALT_HEX)
        sd = table.seeder()
        self.assertEqual(sd("perm", 0), 2823792633)
        self.assertEqual(sd("perm", 107), 2556944649)
        self.assertEqual(sd("perm", 1279), 2586946192)
        for role, index in (("world", 0), ("bootstrap", 0), ("encoding", 5), ("split", 5), ("perms", 0), ("", 0), (None, 0)):
            with self.assertRaises(ValueError):
                sd(role, index)
        for index in (-1, 1280, 2000, 1.0, "3", None, True):
            with self.assertRaises(ValueError):
                sd("perm", index)


class CollisionTests(unittest.TestCase):
    """A patched hash forces collisions; the loop must follow the text of section 7 exactly."""

    def patched(self, forced: dict):
        real = S.seed_from_text

        def fake(text):
            for suffix, seed in forced.items():
                if text.endswith(suffix):
                    return seed
            return real(text)

        return mock.patch.object(S, "seed_from_text", side_effect=fake)

    def test_one_collision_is_resolved_by_k_equal_1_and_recorded(self):
        # world 1 at k = 0 equals the seed accepted for world 0; at k = 1 it is free
        forced = {"|world|0": 2_000_000_007, "|world|1": 2_000_000_007, "|world|1|1": 2_000_000_009}
        with self.patched(forced):
            recs = S.derive_all(CORE, SALT_HEX)
        by = {(r.role, r.index): r for r in recs}
        self.assertEqual((by[("world", 0)].k, by[("world", 0)].seed), (0, 2_000_000_007))
        self.assertEqual((by[("world", 1)].k, by[("world", 1)].seed), (1, 2_000_000_009))
        self.assertEqual(by[("world", 2)].k, 0)  # the next pair starts at k = 0 again
        self.assertEqual(len({r.seed for r in recs}), 1473)

    def test_two_consecutive_collisions_continue_the_same_loop(self):
        forced = {"|world|0": 2_000_000_007, "|world|1": 2_000_000_007, "|world|1|1": 2_000_000_007,
                  "|world|1|2": 2_000_000_011}
        with self.patched(forced):
            recs = S.derive_all(CORE, SALT_HEX)
        by = {(r.role, r.index): r for r in recs}
        self.assertEqual((by[("world", 1)].k, by[("world", 1)].seed), (2, 2_000_000_011))
        self.assertEqual(sum(1 for r in recs if r.k > 0), 1)

    def test_a_collision_across_roles_follows_the_fixed_order(self):
        # encoding 0 collides with world 3 (accepted earlier); the later pair is the one that moves
        forced = {"|world|3": 2_000_000_100, "|encoding|0": 2_000_000_100, "|encoding|0|1": 2_000_000_101}
        with self.patched(forced):
            recs = S.derive_all(CORE, SALT_HEX)
        by = {(r.role, r.index): r for r in recs}
        self.assertEqual((by[("world", 3)].k, by[("world", 3)].seed), (0, 2_000_000_100))
        self.assertEqual((by[("encoding", 0)].k, by[("encoding", 0)].seed), (1, 2_000_000_101))

    def test_a_perm_pair_collides_with_an_earlier_pair_and_it_is_the_later_pair_that_moves(self):
        forced = {"|world|9": 2_000_000_400, "|perm|3": 2_000_000_400, "|perm|3|1": 2_000_000_401}
        with self.patched(forced):
            recs = S.derive_all(CORE, SALT_HEX)
        by = {(r.role, r.index): r for r in recs}
        self.assertEqual((by[("perm", 3)].k, by[("perm", 3)].seed), (1, 2_000_000_401))
        self.assertEqual((by[("world", 9)].k, by[("world", 9)].seed), (0, 2_000_000_400))

    def test_the_bootstrap_pair_is_the_last_of_the_original_193_and_can_move(self):
        forced = {"|world|9": 2_000_000_300, "|bootstrap|0": 2_000_000_300, "|bootstrap|0|1": 2_000_000_301}
        with self.patched(forced):
            recs = S.derive_all(CORE, SALT_HEX)
        self.assertEqual((recs[192].role, recs[192].index, recs[192].k, recs[192].seed), ("bootstrap", 0, 1, 2_000_000_301))
        self.assertEqual(recs[193].k, 0)  # the first perm pair comes after it and starts at k = 0


class SaltDigestTests(unittest.TestCase):
    def test_known_vectors_over_the_decoded_bytes(self):
        self.assertEqual(SALT.digest("00" * 32), "66687aadf862bd776c8fc18b8e9f8e20089714856ee233b3902a591d0d5f2925")
        self.assertEqual(SALT.digest(bytes(range(32)).hex()), "630dcd2966c4336691125448bbb25b4ff412a49c732db2c8abc1b8581bd710dd")

    def test_the_digest_differs_from_the_hash_of_the_hex_text(self):
        import hashlib

        for salt in ("00" * 32, SALT_HEX, bytes(range(32)).hex()):
            self.assertNotEqual(SALT.digest(salt), hashlib.sha256(salt.encode("utf-8")).hexdigest())

    def test_bad_salts_are_refused(self):
        for bad in ("AB" * 32, "ab" * 31, "ab" * 33, "zz" * 32, "", "ab" * 32 + "\n", 12, None, b"\x00" * 32):
            with self.assertRaises(ValueError, msg=repr(bad)):
                SALT.digest(bad)


if __name__ == "__main__":
    unittest.main()
