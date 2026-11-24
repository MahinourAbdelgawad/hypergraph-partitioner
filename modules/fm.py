import math
 
class GainBuckets:
    def __init__(self, pmax):
        pass


    def insert(self, cell, part, gain):
        pass 


    def remove(self, cell):
        pass 


    def update(self, cell, delta):
        pass 

    def get_best(self, part):
        pass 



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

