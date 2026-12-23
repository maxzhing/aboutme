import os
ROOT=os.environ.get('TIMEMACHINE_DATA') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'data')
def p(*a): return os.path.join(ROOT,*a)
