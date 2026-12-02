
import math
import heapq
import random
from time import monotonic

class GainBuckets:
    def __init__(self, pmax):
        self.pmax = pmax 

        #2 min heaps each of size 2*pmax + 1 (-pmax to pmax)
        self.heaps = [ 
            [[] for _ in range(2 * pmax + 1)] for _ in range(2)
        ] 

        self.max_gain = [-1, -1] #the bucket having a cell of highest gain. 
        self.gains = {}
        self.parts = {}


    def insert(self, cell, part, gain):
        self.gains[cell] = gain
        self.parts[cell] = part 

        #gain goes from -pmax to pmax
        index = gain + self.pmax  

        heapq.heappush(self.heaps[part][index], cell)

        if index > self.max_gain[part]:
            self.max_gain[part] = index 


    def remove(self, cell):
        del self.gains[cell] 
        del self.parts[cell]


    def update(self, cell, delta):
        part = self.parts[cell]

        self.gains[cell] += delta  

        index = self.gains[cell] + self.pmax

        heapq.heappush(self.heaps[part][index], cell)

        if index > self.max_gain[part]:
            self.max_gain[part] = index


    def get_gain(self, cell):
        return self.gains[cell]
    

    def get_best(self, part):
        index = self.max_gain[part]
        
        while index >= 0:
            heap = self.heaps[part][index]
            gain = index - self.pmax

            while heap:
                cell = heap[0]

                #value might be stale bc update doesnt delete old entry and remove doesnt edit the heaps
                if self.gains.get(cell) == gain and self.parts.get(cell) == part:
                    self.max_gain[part] = index 
                    return cell 

                #vlaue is still, pop from heap
                heapq.heappop(heap)

            index -= 1

        self.max_gain[part] = -1 
        return None 



class FM:
    def __init__(self, netlist):
        self.netlist = netlist
        self.n = len(self.netlist.cell_names)

        self.upper_bound = math.ceil(0.6 * self.n)
        self.lower_bound = math.floor(0.4 * self.n)

        #build nets of each cell from the netlist
        self.cell_nets = [[] for _ in range(self.n)]
        for net, cells in enumerate(self.netlist.net_cells):
            for cell in cells:
                self.cell_nets[cell].append(net)

        self.pmax = max((len(nets) for nets in self.cell_nets), default=0) 


        self.cell_parts = [] #partition of each cell in alphabetical order
        
        self.net_distribution = [] #num of cells on each part for each net
        self.part_counts = [0, 0] #num of cells in each partition

        self.cutset = 0
        self.locked_cells = [] 
        self.buckets = None 

        self.has_initial_partition = False


    def initial_partitioning(self):
        part0_size = self.n // 2 #equally divide, with part0 getting 1 more if odd
        parts = [0] * part0_size + [1] * (self.n - part0_size) # part 1 has n - part0 cells

        random.shuffle(parts) #randomly shuffle which part each cell goes to
        return parts 

        
    def set_partition(self, netlist, use_init = True):
        # #parts is a list of which part eachcell is on
        # self.cell_parts = list(parts)

        self.has_initial_partition = use_init and netlist.init_part0 is not None 

        if self.has_initial_partition:
            self.cell_parts = [0 if c in netlist.init_part0 else 1 for c in range(self.n)]

        else:
            self.cell_parts = self.initial_partitioning()


        self.locked_cells = [False] * self.n #TODO: handle if there r locked cells fromt he start

        self.part_counts = [0, 0]
        for p in self.cell_parts:
            self.part_counts[p] += 1

        self.net_distribution = []
        self.cutset = 0
        for cells in self.netlist.net_cells:
            distribution = [0, 0]

            for cell in cells:
                distribution[self.cell_parts[cell]] += 1

            self.net_distribution.append(distribution)

            if distribution[0] > 0 and distribution[1] > 0:
                self.cutset += 1


    def is_balanced(self):
        return (
            self.part_counts[0] >= self.lower_bound and self.part_counts[0] <= self.upper_bound
            and self.part_counts[1] >= self.lower_bound and self.part_counts[1] <= self.upper_bound
        )


    def compute_gain(self, cell):
        F = self.cell_parts[cell] #from
        T = 1 - F #to
        gain = 0

        for net in self.cell_nets[cell]:
            distribution = self.net_distribution[net]

            if distribution[F] == 1: #last cell on its side, increment
                gain += 1

            if distribution[T] == 0: #entirely on its side, decrement
                gain -= 1

        return gain 

    
    def set_buckets(self):
        self.locked_cells = [False] * self.n 
        self.buckets = GainBuckets(self.pmax)

        for cell in range(self.n):
            self.buckets.insert(cell, self.cell_parts[cell], self.compute_gain(cell))


    def is_legal(self, cell):
        # check that move does not cause imbalance
        F = self.cell_parts[cell]
        T = 1 - F 

        F_size_new = self.part_counts[F] - 1 
        T_size_new = self.part_counts[T] + 1

        return (self.lower_bound <= F_size_new <= self.upper_bound
            and self.lower_bound <= T_size_new <= self.upper_bound)

    def select_base_cell(self):
        best = None
        best_gain = None
        #consider first cell of highest gain from each bucket array
        for part in (0, 1):
            cell = self.buckets.get_best(part)

            #reject if move causes imbalance
            if cell is None or not self.is_legal(cell):
                continue 

            gain = self.buckets.get_gain(cell)
            if best is None or gain > best_gain or (gain == best_gain and cell < best):
                best = cell
                best_gain = gain 

        return best

        # if neither part has qualifying cell, no more moves attempted
    


    def move_cell(self, cell):
        #lock cell, remove from bucket, check 4 cases to update gains, flip side, update stuff
        F = self.cell_parts[cell]
        T = 1 - F 

        self.locked_cells[cell] = True 
        self.buckets.remove(cell)

        for net in self.cell_nets[cell]:
            distribution = self.net_distribution[net]
            cells = self.netlist.net_cells[net]

            was_cut = distribution[F] > 0 and distribution[T] > 0 

            #critical net before move
            if distribution[T] == 0: #increement gains of all free cells on net(n)
                for c in cells:
                    if not self.locked_cells[c]:
                        self.buckets.update(c, 1)

            elif distribution[T] == 1: #decrement gain of the only T cell on net(n) if it is free
                for c in cells:
                    if self.cell_parts[c] == T and not self.locked_cells[c]:
                        self.buckets.update(c, -1)

            distribution[F] -= 1
            distribution[T] += 1


            #critical net after move
            if distribution[F] == 0: #decrement gains of all free cells on net(n)
                for c in cells:
                    if not self.locked_cells[c]:
                        self.buckets.update(c, -1)

            elif distribution[F] == 1: # increment gain of the only F ceell on net(n) if free
                for c in cells:
                    if self.cell_parts[c] == F and not self.locked_cells[c]:
                        self.buckets.update(c, 1)

            now_cut = distribution[F] > 0 and distribution[T] > 0
            self.cutset += int(now_cut) - int(was_cut)

        self.cell_parts[cell] = T
        self.part_counts[F] -= 1
        self.part_counts[T] += 1
            


    def get_best_prefix(self, moves, keep):
        #reverse every move after keep to restore the best prefix side, net distribution, counts, and cutset
        for cell in reversed(moves[keep:]):
            curr = self.cell_parts[cell]
            other = 1 - curr 

            for net in self.cell_nets[cell]:
                distribution = self.net_distribution[net]

                was_cut = distribution[0] > 0 and distribution[1] > 0

                distribution[curr] -= 1
                distribution[other] += 1

                now_cut = distribution[0] > 0 and distribution[1] > 0

                self.cutset += int(now_cut) - int(was_cut)

            self.cell_parts[cell] = other
            self.part_counts[curr] -= 1
            self.part_counts[other] += 1


    def has_initial_partition(self):
        return self.has_initial_partition

            
        
    def run_pass(self, deadline = None):
        # build buckets
        self.set_buckets()

        # repeat base selection and move cell until no more qualifying cells
        # record cutset after every mve
        moves = []
        cuts = [self.cutset]  # cuts[k] = cut after the first k moves
        while deadline is None or monotonic() < deadline:
            cell = self.select_base_cell()
            if cell is None:
                break
            self.move_cell(cell)
            moves.append(cell)
            cuts.append(self.cutset)

        # pick best prefix
        keep = cuts.index(min(cuts))  # smallest cut, shortest prefix on a tie
        self.get_best_prefix(moves, keep)

        return cuts, keep 


    def run(self, deadline = None):
        #run until it stops improviing
        history = []

        while deadline is None or monotonic() < deadline:
            before = self.cutset

            self.run_pass(deadline=deadline)
            history.append(self.cutset)

            if self.cutset >= before:
                break

        return history


    def get_partitions(self):
        #return 2 lists of cells names for eeach partition
        names = self.netlist.cell_names

        part0 = [names[c] for c in range(len(names)) if self.cell_parts[c] == 0]
        part1 = [names[c] for c in range(len(names)) if self.cell_parts[c] == 1]

        return part0, part1 

