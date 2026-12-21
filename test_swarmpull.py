import pytest

from swarmpull import Swarm, lower_bound, simulate

SMALL = {"peers": 20, "chunks": 32, "up": 2, "down": 8, "origin_up": 4}


@pytest.mark.parametrize("policy", ["rarest", "random", "in-order"])
@pytest.mark.parametrize("thrifty", [False, True])
@pytest.mark.parametrize("p2p", [False, True])
def test_everyone_finishes_and_never_beats_the_bound(policy, thrifty, p2p):
    if thrifty and not p2p:
        pytest.skip("a thrifty origin needs peers to pass chunks on")
    for seed in range(3):
        result = simulate(Swarm(**SMALL, policy=policy, thrifty=thrifty, p2p=p2p), seed)
        assert result.finished
        assert result.ticks >= result.bound


def test_origin_only_sends_one_copy_per_machine_in_the_time_the_bound_says():
    swarm = Swarm(**SMALL, p2p=False)
    result = simulate(swarm)
    assert result.origin_copies == swarm.peers
    assert result.ticks == lower_bound(swarm) == 160


def test_a_thrifty_origin_sends_each_chunk_exactly_once_when_nothing_fails():
    assert simulate(Swarm(**SMALL, thrifty=True)).origin_copies == 1


def test_a_lost_chunk_is_fetched_again():
    result = simulate(Swarm(**SMALL, thrifty=True, leave=True, crash=0.02), seed=1)
    assert result.finished
    assert result.origin_copies >= 1


def test_same_seed_same_result():
    assert simulate(Swarm(**SMALL), 7) == simulate(Swarm(**SMALL), 7)


def test_bad_settings_are_refused():
    with pytest.raises(ValueError):
        simulate(Swarm(policy="newest"))
    with pytest.raises(ValueError):
        simulate(Swarm(up=0))
