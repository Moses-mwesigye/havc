

# Robust sympy import
try:
    import sympy
    from sympy import symbols, simplify as sympy_simplify
except ImportError:
    sympy = None
    def symbols(name):
        raise ImportError("sympy is required for symbolic execution.")
    def sympy_simplify(x):
        return x
    print("Warning: sympy is not installed. Symbolic execution will not work.")

import copy


# Sympy-based symbolic stubs
def BitVec(name, bits):
    return symbols(name) if sympy else name

def BitVecVal(val, bits):
    return val

def is_bv_value(val):
    return isinstance(val, int)

def If(cond, true_val, false_val):
    return true_val if cond else false_val

def UDiv(a, b):
    return a // b

def URem(a, b):
    return a % b

def UGT(a, b):
    return a > b

def ULT(a, b):
    return a < b

class Solver:
    def __init__(self):
        self.constraints = []
    def set(self, *args, **kwargs):
        pass
    def push(self):
        pass
    def pop(self):
        pass
    def add(self, constraint):
        self.constraints.append(constraint)
    def check(self):
        return 'sat'
    def model(self):
        return {}




def get_params(param: str, input: str) -> str:
    """Get value for a parameter from MyGlobals.st."""
    key = param + str(input)
    if key in MyGlobals.st:
        return MyGlobals.st[key]
    else:
        print(f'need to set the parameters: {key}')
        exit(4)


def is_params(param: str, input: str) -> bool:
    """Check if a parameter is set in MyGlobals.st."""
    return (param + str(input)) in MyGlobals.st


def set_params(param: str, input: str, value: str) -> None:
    """Set a parameter value in MyGlobals.st."""
    MyGlobals.st[param + str(input)] = value



def initialize_params(read_from_blockchain: bool, c_address: str) -> None:
    """Initialize blockchain parameters in MyGlobals.st."""
    MyGlobals.st = {}
    MyGlobals.st['my_address'] = MyGlobals.adversary_account
    MyGlobals.st['contract_address'] = c_address
    if read_from_blockchain:
        MyGlobals.st['contract_balance'] = str(MyGlobals.web3.eth.getBalance(c_address) + 1).zfill(64)
    else:
        MyGlobals.st['contract_balance'] = '7' * 64
    MyGlobals.st['gas'] = '765432'.zfill(64)
    MyGlobals.st['gas_limit'] = f'{5000000:x}'.zfill(64)
    MyGlobals.st['gas_price'] = '123'.zfill(64)
    MyGlobals.st['time_stamp'] = f'{0x7687878:x}'.zfill(64)
    MyGlobals.st['block_number'] = '545454'.zfill(64)




def print_params() -> None:
    """Print all parameters in MyGlobals.st."""
    for s in MyGlobals.st:
        print(f'{s:>20} : {MyGlobals.st[s]}')




def create_configuration(stack, mmemory, storage) -> dict:
    """Create a configuration dictionary from stack, memory, and storage."""
    nc = {
        'stack': copy.deepcopy(stack),
        'mmemory': copy.deepcopy(mmemory),
        'storage': copy.deepcopy(storage)
    }
    return nc
    

def add_configuration(step, configurations, nc) -> None:
    """Add a configuration to the configurations dict for a given step."""
    if step in configurations:
        configurations[step].append(nc)
    else:
        configurations[step] = [nc]


def configuration_exist(step, configurations, nc) -> bool:
    """Check if a configuration exists for a given step."""
    if step not in configurations:
        return False
    for os in configurations[step]:
        if os['stack'] != nc['stack']:
            continue
        if os['mmemory'] != nc['mmemory']:
            continue
        if os['storage'] != nc['storage']:
            continue
        return True
    return False
    
    

def seen_configuration(configurations, ops, position, stack, mmemory, storage) -> bool:
    """Check if a configuration has been seen; add if not."""
    step = ops[position]['id']
    nc = create_configuration(stack, mmemory, storage)
    if configuration_exist(step, configurations, nc):
        return True
    else:
        add_configuration(step, configurations, nc)
    return False
        


def print_configuration(conf) -> None:
    """Print stack and storage for each configuration in conf."""
    from misc import print_stack, print_storage
    for c in conf:
        print_stack(c['stack'])
        print_storage(c['storage'])



class MyGlobals(object):


    MAX_JUMP_DEPTH          = 60                    # path length in CFG
    MAX_CALL_DEPTH          = 0                     # different function calls to the contract
    MAX_VISITED_NODES       = 2000                  # sum of all paths in search of one contract
    max_calldepth_in_normal_search = 3

    ETHER_LOCK_GOOD_IF_CAN_CALL = True

    st = {}

    #
    # Z3 solver
    # 
    s = None
    SOLVER_TIMEOUT = 10000          #timeout

    search_condition_found = False
    stop_search = False
    visited_nodes = 0

    last_eq_step = -1
    last_eq_func = -1

    symbolic_vars = []
    no_function_calls = 0
    function_calls = {}


    symbolic_sha = False
    symbolic_load = False


    # Params related to blockchain
    port_number = '8550'
    confirming_transaction ='0x3094c123bd9ffc3f41dddefd3ea88e4296e45015b62e892f8bdf9d1b645ef2d2'
    etherbase_account = '0x69190bde29255c02363477462f17e816a9533d3a'
    adversary_account = '5a1cd1d07d9f59898c434ffc90a74ecd937feb12'
    sendingether_account = '564625b3ae8d0602a8fc0fe22c884b091098417f'
    send_initial_wei = 44
    web3 = None

    # 
    debug = False
    read_from_blockchain = False
    checktype = 0
    exec_as_script = False





# from z3 import Solver

def clear_globals() -> None:
    """Reset global solver and search state in MyGlobals."""
    MyGlobals.s = Solver()
    MyGlobals.s.set("timeout", MyGlobals.SOLVER_TIMEOUT)
    MyGlobals.search_condition_found = False
    MyGlobals.stop_search = False
    MyGlobals.visited_nodes = 0
    MyGlobals.no_function_calls = 0
    MyGlobals.function_calls = {}




    




