"""AIMA Python CSP subset; see README.md and LICENSE in this directory."""

def count(seq):
    """Count the number of items in sequence that are interpreted as true."""
    return sum(map(bool, seq))


def first(iterable, default=None):
    """Return the first element of an iterable; or default."""
    return next(iter(iterable), default)


class CSP:
    """This class describes finite-domain Constraint Satisfaction Problems.
    A CSP is specified by the following inputs::

        variables   A list of variables; each is atomic (e.g. int or string).
        domains     A dict of {var:[possible_value, ...]} entries.
        neighbors   A dict of {var:[var,...]} that for each variable lists
                    the other variables that participate in constraints.
        constraints A function f(A, a, B, b) that returns true if neighbors
                    A, B satisfy the constraint when they have values A=a, B=b

    In the textbook and in most mathematical definitions, the
    constraints are specified as explicit pairs of allowable values,
    but the formulation here is easier to express and more compact for
    most cases (for example, the n-Queens problem can be represented
    in O(n) space using this notation, instead of O(n^4) for the
    explicit representation). In terms of describing the CSP as a
    problem, that's all there is.

    However, the class also supports data structures and methods that help you
    solve CSPs by calling a search function on the CSP. Methods and slots are
    as follows, where the argument 'a' represents an assignment, which is a
    dict of {var:val} entries::

        assign(var, val, a)     Assign a[var] = val; do other bookkeeping
        unassign(var, a)        Do del a[var], plus other bookkeeping
        nconflicts(var, val, a) Return the number of other variables that
                                conflict with var=val
        curr_domains[var]       Slot: remaining consistent values for var
                                Used by constraint propagation routines.

    The following methods are used only by graph_search and tree_search::

        actions(state)          Return a list of actions
        result(state, action)   Return a successor of state
        goal_test(state)        Return true if all constraints satisfied

    The following are just for debugging purposes::

        nassigns                Slot: tracks the number of assignments made
        display(a)              Print a human-readable representation
    """

    def __init__(self, variables, domains, neighbors, constraints):
        """Construct a CSP problem. If variables is empty, it becomes domains.keys()."""
        variables = variables or list(domains.keys())
        self.variables = variables
        self.domains = domains
        self.neighbors = neighbors
        # store the constraint relation privately and expose it through the
        # constraints() method below, which counts every consistency check
        self.constraint_relation = constraints
        self.curr_domains = None
        self.nassigns = 0
        self.nbacktracks = 0
        self.nchecks = 0

    def constraints(self, A, a, B, b):
        """Return True if neighbors A, B satisfy the constraint when A=a, B=b.
        Every call is tallied in self.nchecks, so callers can measure the number
        of consistency checks performed (e.g. to reproduce the benchmarks in
        Figure 6.1), just as self.nassigns tallies the assignments made."""
        self.nchecks += 1
        return self.constraint_relation(A, a, B, b)

    def assign(self, var, val, assignment):
        """Add {var: val} to assignment; Discard the old value if any."""
        assignment[var] = val
        self.nassigns += 1

    def unassign(self, var, assignment):
        """Remove {var: val} from assignment.
        DO NOT call this if you are changing a variable to a new value;
        just call assign for that."""
        if var in assignment:
            del assignment[var]

    def nconflicts(self, var, val, assignment):
        """Return the number of conflicts var=val has with other variables."""

        # Subclasses may implement this more efficiently
        def conflict(var2):
            return var2 in assignment and not self.constraints(var, val, var2, assignment[var2])

        return count(conflict(v) for v in self.neighbors[var])

    def count_lost_values(self, var, val, assignment):
        """Return how many values would be ruled out in the domains of the
        unassigned neighbours of var if var were assigned val (the count used
        by the least-constraining-value heuristic)."""
        return count(not self.constraints(var, val, neighbor, dval)
                     for neighbor in self.neighbors[var] if neighbor not in assignment
                     for dval in self.domains[neighbor])

    def display(self, assignment):
        """Show a human-readable representation of the CSP."""
        # Subclasses can print in a prettier way, or display with a GUI
        print(assignment)

    # These methods are for the tree and graph-search interface:

    def actions(self, state):
        """Return a list of applicable actions: non conflicting
        assignments to an unassigned variable."""
        if len(state) == len(self.variables):
            return []
        else:
            assignment = dict(state)
            var = first([v for v in self.variables if v not in assignment])
            return [(var, val) for val in self.domains[var]
                    if self.nconflicts(var, val, assignment) == 0]

    def result(self, state, action):
        """Perform an action and return the new state."""
        (var, val) = action
        return state + ((var, val),)

    def goal_test(self, state):
        """The goal is to assign all variables, with all constraints satisfied."""
        assignment = dict(state)
        return (len(assignment) == len(self.variables)
                and all(self.nconflicts(variables, assignment[variables], assignment) == 0
                        for variables in self.variables))

    # These are for constraint propagation

    def support_pruning(self):
        """Make sure we can prune values from domains. (We want to pay
        for this only if we use it.)"""
        if self.curr_domains is None:
            self.curr_domains = {v: list(self.domains[v]) for v in self.variables}

    def suppose(self, var, value):
        """Start accumulating inferences from assuming var=value."""
        self.support_pruning()
        removals = [(var, a) for a in self.curr_domains[var] if a != value]
        self.curr_domains[var] = [value]
        return removals

    def prune(self, var, value, removals):
        """Rule out var=value."""
        self.curr_domains[var].remove(value)
        if removals is not None:
            removals.append((var, value))

    def choices(self, var):
        """Return all values for var that aren't currently ruled out."""
        return (self.curr_domains or self.domains)[var]

    def infer_assignment(self):
        """Return the partial assignment implied by the current inferences."""
        self.support_pruning()
        return {v: self.curr_domains[v][0]
                for v in self.variables if 1 == len(self.curr_domains[v])}

    def restore(self, removals):
        """Undo a supposition and all inferences from it."""
        for B, b in removals:
            self.curr_domains[B].append(b)

    # This is for min_conflicts search

    def conflicted_vars(self, current):
        """Return a list of variables in current assignment that are in conflict"""
        return [var for var in self.variables
                if self.nconflicts(var, current[var], current) > 0]


def first_unassigned_variable(assignment, csp):
    """The default variable order."""
    return first([var for var in csp.variables if var not in assignment])


def unordered_domain_values(var, assignment, csp):
    """The default value order."""
    return csp.choices(var)


class ArcQueue(dict):
    """An insertion-ordered set of arcs, the queue of AC3, AC3b and AC4 when no
    heuristic orders it: pop returns the arc added last. Unlike a set, its order
    does not depend on the hash of the variables, so the checks counted and the
    order of the prunings are the same in every run (whatever PYTHONHASHSEED)."""

    def __init__(self, arcs=()):
        super().__init__((arc, None) for arc in arcs)

    def add(self, arc):
        self[arc] = None

    def pop(self):
        return self.popitem()[0]

    def discard(self, arc):
        super().pop(arc, None)

def no_arc_heuristic(csp, queue):
    """Return the arc queue unchanged (no ordering heuristic for AC3)."""
    return queue

def AC3(csp, queue=None, removals=None, arc_heuristic=no_arc_heuristic):
    """[Figure 6.3]"""
    queue = ArcQueue((Xi, Xk) for Xi in csp.variables for Xk in csp.neighbors[Xi]) if queue is None \
        else ArcQueue(queue)
    csp.support_pruning()
    queue = arc_heuristic(csp, queue)
    checks = 0
    while queue:
        (Xi, Xj) = queue.pop()
        revised, checks = revise(csp, Xi, Xj, removals, checks)
        if revised:
            if not csp.curr_domains[Xi]:
                return False, checks  # CSP is inconsistent
            for Xk in csp.neighbors[Xi]:
                if Xk != Xj:
                    queue.add((Xk, Xi))
    return True, checks

def revise(csp, Xi, Xj, removals, checks=0):
    """Return true if we remove a value."""
    revised = False
    for x in csp.curr_domains[Xi][:]:
        # If Xi=x conflicts with Xj=y for every possible y, eliminate Xi=x
        # if all(not csp.constraints(Xi, x, Xj, y) for y in csp.curr_domains[Xj]):
        conflict = True
        for y in csp.curr_domains[Xj]:
            if csp.constraints(Xi, x, Xj, y):
                conflict = False
            checks += 1
            if not conflict:
                break
        if conflict:
            csp.prune(Xi, x, removals)
            revised = True
    return revised, checks

def mrv(assignment, csp):
    """Minimum-remaining-values heuristic."""
    return min([v for v in csp.variables if v not in assignment],
                             key=lambda var: num_legal_values(csp, var, assignment))

def num_legal_values(csp, var, assignment):
    """Count currently legal choices, including when no inference prunes domains."""
    return count(csp.nconflicts(var, val, assignment) == 0 for val in csp.choices(var))

def forward_checking(csp, var, value, assignment, removals):
    """Prune neighbor values inconsistent with var=value."""
    csp.support_pruning()
    for B in csp.neighbors[var]:
        if B not in assignment:
            for b in csp.curr_domains[B][:]:
                if not csp.constraints(var, value, B, b):
                    csp.prune(B, b, removals)
            if not csp.curr_domains[B]:
                return False
    return True

def mac(csp, var, value, assignment, removals, constraint_propagation=AC3):
    """Maintain arc consistency: False if propagating var=value wipes out a domain."""
    consistent, _ = constraint_propagation(csp, [(X, var) for X in csp.neighbors[var]], removals)
    return consistent


def no_inference(csp, var, value, assignment, removals):
    """The default inference step for backtracking: do nothing and always succeed."""
    return True


def backtracking_search(csp, select_unassigned_variable=first_unassigned_variable,
                        order_domain_values=unordered_domain_values, inference=no_inference,
                        check_timeout=None):
    """[Figure 6.5]"""

    def check():
        if check_timeout is not None:
            check_timeout()

    def backtrack(assignment):
        check()
        if len(assignment) == len(csp.variables):
            return assignment
        var = select_unassigned_variable(assignment, csp)
        for value in order_domain_values(var, assignment, csp):
            check()
            if 0 == csp.nconflicts(var, value, assignment):
                csp.assign(var, value, assignment)
                removals = csp.suppose(var, value)
                if inference(csp, var, value, assignment, removals):
                    result = backtrack(assignment)
                    if result is not None:
                        return result
                csp.restore(removals)
        check()
        csp.unassign(var, assignment)
        csp.nbacktracks += 1
        return None

    result = backtrack({})
    assert result is None or csp.goal_test(result)
    check()
    return result

