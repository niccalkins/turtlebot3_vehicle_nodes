from scipy.signal import correlate
import numpy as np

def main():
    a = np.array([0,0,1,2,1,0,0])
    b = np.array([1,2,1,0,0,0,0])
    print(correlate(a,b))
main()