from sentience.beliefs import BeliefStore
from sentience.navigator import Navigator
from sentience.types import BudgetConfig, CellPerception, TileType


def test_astar_finds_path_around_wall():
    store = BeliefStore(BudgetConfig())
    cells = []
    # 7x7 grid with outer border walls and inner wall at x=3, y in 1..4
    for x in range(7):
        for y in range(7):
            is_border = x in (0, 6) or y in (0, 6)
            is_inner_wall = (x == 3 and y < 5)
            tt = TileType.WALL.value if (is_border or is_inner_wall) else TileType.EMPTY.value
            cells.append(CellPerception(x=x, y=y, tile_type=tt))
    store.update_from_observation(0, cells)

    nav = Navigator(BudgetConfig(max_nodes_expanded_per_tick=200))
    res = nav.plan(start=(1, 1), goal=(5, 1), belief_store=store, step=0)
    assert res.path is not None
    assert res.path[0] == (1, 1)
    assert res.path[-1] == (5, 1)
    assert (3, 1) not in res.path
    assert (3, 5) in res.path


def test_budgeted_astar_respects_node_limit():
    store = BeliefStore(BudgetConfig(max_nodes_expanded_per_tick=10, max_belief_size=2000))
    cells = [CellPerception(x=x, y=y, tile_type=TileType.EMPTY.value) for x in range(25) for y in range(25)]
    store.update_from_observation(0, cells)

    nav = Navigator(BudgetConfig(max_nodes_expanded_per_tick=10))
    res = nav.plan(start=(0, 0), goal=(24, 24), belief_store=store, step=0)
    assert res.nodes_expanded <= 10
    assert res.info_loss is True
    assert res.path is not None


def test_replan_interval_and_cache_invalidation():
    cfg = BudgetConfig(re_plan_interval=5)
    store = BeliefStore(cfg)
    cells = [CellPerception(x=x, y=0, tile_type=TileType.EMPTY.value) for x in range(6)]
    store.update_from_observation(0, cells)

    nav = Navigator(cfg)
    r1 = nav.plan(start=(0, 0), goal=(5, 0), belief_store=store, step=0)
    assert r1.replanned is True
    store.acknowledge_boundary_change()

    r2 = nav.plan(start=(1, 0), goal=(5, 0), belief_store=store, step=1)
    assert r2.replanned is False

    store.update_from_observation(2, [CellPerception(x=3, y=0, tile_type=TileType.WALL.value)])
    r3 = nav.plan(start=(2, 0), goal=(5, 0), belief_store=store, step=2)
    assert r3.replanned is True
