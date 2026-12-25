"""T-SEG-7 of the M4.8 runner for the second half of the book trials (``tests/m4_8_poison_support.py``)."""

import pytest

from m4_8_poison_support import check_poisoned_post_side


pytestmark = [pytest.mark.slow, pytest.mark.usefixtures("reused_engine_inputs")]


def test_t_seg_7_poisoning_one_side_leaves_the_other_segment_byte_identical(tmp_path_factory):
    check_poisoned_post_side(tmp_path_factory, half=1)
