import math
import heapq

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
        del self.gain[cell] 
        del self.part[cell]


    def update(self, cell, delta):
        part = self.part[cell]

        self.gain[cell] += delta  

        index = self.gain[cell] + self.pmax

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
        n = len(self.netlist.cell_names)

        self.upper_bound = math.ceil(0.6 * n)
        self.lower_bound = math.floor(0.4 * n)

        self.cell_part= [] #partition of each cell in alphabetical order
        
        self.net_distribution = [] #num of cells on each part for each net
        self.part_counts = [0, 0] #num of cells in each partition

        self.cutset = 0
        self.locked_cells = [] 
        self.buckets = None 

        

    def set_partition(self, part):
        #TODO: build partition (net distribution, size, cut, balance bounds, fixed cells)
        pass


    def is_balanced(self):
        return (
            self.part_counts[0] >= self.lower_bound and self.part_counts[0] <= self.upper_bound
            and self.part_counts[1] >= self.lower_bound and self.part_counts[1] <= self.upper_bound
        )


    def compute_gain(self, cell):
        #TODO: compute cells gain from net distribution
        pass

    
    def set_buckets(self):
        #TODO: compute every cells gains and fill gain buckets
        pass


    def is_legal(self, cell):
        #TODO: check that move does not cause imbalance
        pass 

    def select_base_cell(self):
        #TODO
        pass 


    def move_cell(self, cell):
        #TODO: lock cell, remove from bucket, check 4 cases to update gains, flip side, update stuff
        pass 



    def get_best_prefix(self, moves, keep):
        #TODO: reverse every move after keep to restore the best prefix side, net distribution, counts, and cutset
        pass


    def run_pass(self):
        #TODO: entrypoint for algorithm
        # build buckets
        # repeat base selection and move cell until no more qualifying cells
        # record cutset after every mve
        # pick best prefix
        pass 


    def run(self):
        #TODO: run until it stops improviing
        pass


    def get_partitions(self):
        #TODO: return 2 lists of cells names for eeach partition
        pass 

