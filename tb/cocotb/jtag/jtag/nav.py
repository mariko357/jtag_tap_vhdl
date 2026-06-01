from jtag.states import JTAGState
import networkx as nx
import matplotlib.pyplot as plt

TRANSITIONS = {
    JTAGState.TEST_LOGIC_RESET: {
        0: JTAGState.RUN_TEST_IDLE,
        1: JTAGState.TEST_LOGIC_RESET,
    },
    JTAGState.RUN_TEST_IDLE: {
        0: JTAGState.RUN_TEST_IDLE,
        1: JTAGState.SELECT_DR_SCAN,
    },
    JTAGState.SELECT_DR_SCAN: {
        0: JTAGState.CAPTURE_DR,
        1: JTAGState.SELECT_IR_SCAN,
    },
    JTAGState.CAPTURE_DR: {
        0: JTAGState.SHIFT_DR,
        1: JTAGState.EXIT1_DR,
    },
    JTAGState.SHIFT_DR: {
        0: JTAGState.SHIFT_DR,
        1: JTAGState.EXIT1_DR,
    },
    JTAGState.EXIT1_DR: {
        0: JTAGState.PAUSE_DR,
        1: JTAGState.UPDATE_DR,
    },
    JTAGState.PAUSE_DR: {
        0: JTAGState.PAUSE_DR,
        1: JTAGState.EXIT2_DR,
    },
    JTAGState.EXIT2_DR: {
        0: JTAGState.SHIFT_DR,
        1: JTAGState.UPDATE_DR,
    },
    JTAGState.UPDATE_DR: {
        0: JTAGState.RUN_TEST_IDLE,
        1: JTAGState.SELECT_DR_SCAN,
    },
    JTAGState.SELECT_IR_SCAN: {
        0: JTAGState.CAPTURE_IR,
        1: JTAGState.TEST_LOGIC_RESET,
    },
    JTAGState.CAPTURE_IR: {
        0: JTAGState.SHIFT_IR,
        1: JTAGState.EXIT1_IR,
    },
    JTAGState.SHIFT_IR: {
        0: JTAGState.SHIFT_IR,
        1: JTAGState.EXIT1_IR,
    },
    JTAGState.EXIT1_IR: {
        0: JTAGState.PAUSE_IR,
        1: JTAGState.UPDATE_IR,
    },
    JTAGState.PAUSE_IR: {
        0: JTAGState.PAUSE_IR,
        1: JTAGState.EXIT2_IR,
    },
    JTAGState.EXIT2_IR: {
        0: JTAGState.SHIFT_IR,
        1: JTAGState.UPDATE_IR,
    },
    JTAGState.UPDATE_IR: {
        0: JTAGState.RUN_TEST_IDLE,
        1: JTAGState.SELECT_DR_SCAN,
    },
}

def navigate(state_from: JTAGState, state_to: JTAGState):
    G = nx.DiGraph()
    for state, transitions in TRANSITIONS.items():
        for tms, next_state in transitions.items():
            edge = G.add_edge(state, next_state, tms=tms)
    path = nx.shortest_path(G, source=state_from, target=state_to)
    tms_map = nx.get_edge_attributes(G, 'tms')
    tms = [tms_map[(path[i], path[i + 1])] for i in range(len(path) - 1)]
    return path, tms