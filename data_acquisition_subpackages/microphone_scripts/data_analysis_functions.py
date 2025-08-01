#!/usr/bin/env python

"""This script contains analysis function objects that can be used to
operate on input microphone data. Each analysis function must be initialized
with a "params" dictionary. The object's analyze data function will then be
used to operate on an input dataset of microphone data.
"""

import os
from abc import ABC, abstractmethod
import numpy as np
import csv
from scipy.signal import correlate

class DataAnalysis(ABC):
    """Defines function calles needed from data analysis objects.
    
    Every data analysis class needs to have the analyze data method.
    This is the method called by the mic scan executable to operate
    on the input data it is sampling from the Daqhat. The mic scan
    executable will always give an array of data as an input.
    
    data (np.ndarray): vector of data sample from Daqhat
    
    This method will output a float representing a cost value.
    
    This cost value will then be sent via a serial connection to the
    RPi responsible for running ROS specific tasks.
    
    Class Methods:
        analyze_data: gives the output cost value with 
        call signature analyze_data(data)
    """

    @abstractmethod
    def analyze_data(self, data):
        """Every data analysis object must have an analyze data function.
        
        This function depends on an input dataset of microphone data taken
        from the Daqhat.
        """

        pass # This is an abstract method, no implementation here.

class RMS_Value(DataAnalysis):
    """This class calculates the RMS value of a dataset.
    
    This class takes the root mean square calculation of the
    incoming data. This result is then converted to decibels
    using a reference pressure. This result is then multiplied
    by -1 for use with an ESC algorithm for finding minimums.
    """

    def __init__(self, params):
        """This initializes the data analysis object.

        The params input should be a dictionary with the following keys
        "params":{
            "pref": float
        }
        """

        # Define the reference pressure for dB calculation
        self.pref = params["pref"]
    
    def analyze_data(self, data):
        """This operates on the input dataset to produce a cost value result."""

        # Calculate the RMS value of the data
        rms_value = np.sqrt(np.sum(np.square(data/self.pref))/len(data))
        # Convert to decibels
        spl_value = 20*np.log10(rms_value)
        # Return the sound pressure level (dB) value
        return spl_value*-1

class One_Third_Octave_Value(DataAnalysis):
    """This class calculates a cost value based on 1/3 octave data.
    
    This class takes in the microphone data and takes the discrete
    fourier transform to get fourier coefficients. With this information
    it then computes the spectrum of the sound pressure level using the
    discrete form of Parseval's theorem, and the reference pressure for
    air. It then organizes this sound pressure level data into 1/3 octave
    bands.

    The user has the option to apply A weighting to the 1/3 octave sound
    pressure level data.

    The user can select preferred octave bands of interest to use to
    calculate a cost value. The user must provide a reference for these
    octave bands of interest. The squared difference of the sound pressure
    level between the measured and reference 1/3 octave bands is computed.
    The user can then apply some weights to this array of squared differences.
    Finally this array of weighted squared differences is summed up to arrive
    at a cost value.

    Reference:
    Salomons, Erik M. Computational atmospheric acoustics.
    Springer Science & Business Media, 2001.

    See the Appendix B.4 section, pages 102 - 108
    """

    def __init__(self, params):
        """This initializes the data analysis object.

        The params input should be a dictionary with the following keys
        "params":{
            "pref": float,
            "sample_size": int,
            "apply_a_weights": boolean,
            "octaves_of_interest": list,
            "reference_spl_values": list,
            "squared_difference_weights": list
        }
        """

        # Define the reference pressure for dB calculation
        self.pref = params["pref"]
        # Variable n is the size of the input data,
        # the size of the fft result, and num of freq bins
        self.sample_size = params["sample_size"]
        # Create the window function
        self.window = np.blackman(self.sample_size)
        # Determine whether to apply A weighting
        self.apply_a_weights = params["apply_a_weights"]

        # Define tau, the sample period, based off known sampling frequency
        tau = 1/51200 # in seconds
        # Define the list of narrow band frequencies
        f_narrow_list = np.linspace(0, int(self.sample_size/2)-1, int(self.sample_size/2))/(self.sample_size*tau)
        f_narrow_list = f_narrow_list.tolist()

        # Define the list of preferred 1/3 octave band center frequencies (in Hz)
        f_center_list = [12.5, 16, 20, 25, 31.25, 40, 50, 63, 80, 100, 125, 160, 200]
        f_center_list = f_center_list + [250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000]
        f_center_list = f_center_list + [2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000, 20000]
        # Define the limit factor for 1/3 octave, the upper and lower bounds
        # of an octave band are found with the equation: 2**(+-limit_factor)*f_center
        limit_factor = 1/6

        # Create the contributions matrix
        self.contributions_matrix = construct_contributions_matrix(
            f_narrow_list, f_center_list, limit_factor, self.sample_size
        )

        # Define the list of A weights for 1/3 octave bands
        a_weight_list = [-63.6, -56.4, -50.4, -44.8, -39.5, -34.5, -30.3, -26.2, -22.4, -19.1, -16.2, -13.2, -10.8]
        a_weight_list = a_weight_list + [-8.7, -6.6, -4.8, -3.2, -1.9, -0.8, 0.0, 0.6, 1.0, 1.2]
        a_weight_list = a_weight_list + [1.3, 1.2, 1.0, 0.6, -0.1, -1.1, -2.5, -4.3, -6.7, -9.3]
        self.a_weight_list = a_weight_list


        # Gather octave bands of interest
        octaves_interest = params["octaves_of_interest"]
        # Assert that these bands are in the list of preferred 1/3 octave band center frequencies
        for octave in octaves_interest:
            warn_msg = "\n".join([
                "Frequency "+str(octave)+" is not in the list of preferred ",
                "1/3 octave band center frequencies: "+str(f_center_list)
            ])
            assert octave in f_center_list, warn_msg
        # Get the size of the list of octaves of interest
        size = len(octaves_interest)
        # Gather the reference spl values at these bands of interest
        self.reference_values = params["reference_spl_values"]
        # Assert that this list is the same size as the octave bands of interest
        warn_msg = "\n".join([
            "Reference values list: "+str(self.reference_values)+" is not ",
            "the same size as the bands of interest: "+str(octaves_interest)
        ])
        assert len(self.reference_values) == size, warn_msg
        # Get the weights to multiply the squared difference
        # between measured and reference octave values
        self.difference_weights = params["squared_difference_weights"]
        # Assert that this list is the same size as the octave bands of interest
        warn_msg = "\n".join([
            "Difference weights list: "+str(self.difference_weights)+" is not ",
            "the same size as the bands of interest: "+str(octaves_interest)
        ])
        assert len(self.difference_weights) == size, warn_msg

        # Create an array that holds the indices of the 
        # desired bands from the center band list
        self.desired_band_indices = [f_center_list.index(f) for f in f_center_list if f in octaves_interest]

    def analyze_data(self, data):
        """This operates on the input dataset to produce a cost value result."""

        # Apply the window to the dataset
        window_data = np.multiply(self.window, data)
        # Compute the fft of the dataset
        f_coeff = np.fft.fft(window_data, n=self.sample_size)
        # Take the magnitude of every fourier coefficient
        f_coeff_mag = np.abs(f_coeff)
        # Calculate (p^2_n)_av as seen in eqn (B.30)
        p_sqrd_n_av = 2*np.multiply(f_coeff_mag, f_coeff_mag)/(self.sample_size**2)
        # Calculate the spectrum of sound pressure level in eqn (B.32)
        spl_spect = 10*np.log10(p_sqrd_n_av/self.pref**2)

        # Define a list to hold data
        pow_data = []
        # Take 10 to the power of the spl value divided by ten,
        # this is the term being summed on the RHS in eqn (B.35)
        for value in spl_spect:
            pow_data.append(np.power(10, value/10))
        # Convert to array
        pow_data = np.array(pow_data)

        # Multiply the narrow band spl spectrum array by the band contributions matrix,
        # this organizes the narrow band data into the 1/3 octave bands
        intermediate_step = np.matmul(pow_data, self.contributions_matrix).tolist()[0]
        # Take 10*log10() of this dataset to complete equation (B.35)
        spl_octave_spectrum = 10*np.log10(intermediate_step)

        # Apply A weighting to the octave band spectra if desired
        if self.apply_a_weights:
            spl_octave_spectrum = np.multiply(self.a_weight_list, spl_octave_spectrum)

        # Get an array which only contains measurement data in the desired octave bands
        measured_data = []
        for index in self.desired_band_indices:
            measured_data.append(spl_octave_spectrum[index])

        # Create an array of squared differences between measured and reference data
        sqrd_dif_array = np.square(np.array(measured_data) - np.array(self.reference_values))

        # Apply weights to these squared differences
        weighted_array = np.multiply(sqrd_dif_array, self.difference_weights)

        # Take the sum of this weighted array to get the cost value
        cost_value = np.sum(weighted_array)

        return cost_value

class Octave_Value(DataAnalysis):
    """This class calculates a cost value based on octave data.
    
    This class takes in the microphone data and takes the discrete
    fourier transform to get fourier coefficients. With this information
    it then computes the spectrum of the sound pressure level using the
    discrete form of Parseval's theorem, and the reference pressure for
    air. It then organizes this sound pressure level data into octave
    bands.

    The user has the option to apply A weighting to the octave sound
    pressure level data.

    The user can select preferred octave bands of interest to use to
    calculate a cost value. The user must provide a reference for these
    octave bands of interest. The squared difference of the sound pressure
    level between the measured and reference octave bands is computed.
    The user can then apply some weights to this array of squared differences.
    Finally this array of weighted squared differences is summed up to arrive
    at a cost value.

    Reference:
    Salomons, Erik M. Computational atmospheric acoustics.
    Springer Science & Business Media, 2001.

    See the Appendix B.4 section, pages 102 - 108
    """

    def __init__(self, params):
        """This initializes the data analysis object.

        The params input should be a dictionary with the following keys
        "params":{
            "pref": float,
            "sample_size": int,
            "apply_a_weights": boolean,
            "octaves_of_interest": list,
            "reference_spl_values": list,
            "squared_difference_weights": list
        }
        """

        # Define the reference pressure for dB calculation
        self.pref = params["pref"]
        # Variable n is the size of the input data,
        # the size of the fft result, and num of freq bins
        self.sample_size = params["sample_size"]
        # Create the window function
        self.window = np.blackman(self.sample_size)
        # Determine whether to apply A weighting
        self.apply_a_weights = params["apply_a_weights"]

        # Define tau, the sample period, based off known sampling frequency
        tau = 1/51200 # in seconds
        # Define the list of narrow band frequencies
        f_narrow_list = np.linspace(0, int(self.sample_size/2)-1, int(self.sample_size/2))/(self.sample_size*tau)
        f_narrow_list = f_narrow_list.tolist()

        # Define the list of preferred 1/3 octave band center frequencies (in Hz)
        f_center_list = [16, 31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
        # Define the limit factor for 1/3 octave, the upper and lower bounds
        # of an octave band are found with the equation: 2**(+-limit_factor)*f_center
        limit_factor = 1/2

        # Create the contributions matrix
        self.contributions_matrix = construct_contributions_matrix(
            f_narrow_list, f_center_list, limit_factor, self.sample_size
        )

        # Define the list of A weights for octave bands
        self.a_weight_list = [-56.4, -39.5, -26.2, -16.2, -8.7, -3.2, 0.0, 1.2, 1.0, -1.1, -6.7]


        # Gather octave bands of interest
        octaves_interest = params["octaves_of_interest"]
        # Assert that these bands are in the list of preferred octave band center frequencies
        for octave in octaves_interest:
            warn_msg = "\n".join([
                "Frequency "+str(octave)+" is not in the list of preferred ",
                "octave band center frequencies: "+str(f_center_list)
            ])
            assert octave in f_center_list, warn_msg
        # Get the size of the list of octaves of interest
        size = len(octaves_interest)
        # Gather the reference spl values at these bands of interest
        self.reference_values = params["reference_spl_values"]
        # Assert that this list is the same size as the octave bands of interest
        warn_msg = "\n".join([
            "Reference values list: "+str(self.reference_values)+" is not ",
            "the same size as the bands of interest: "+str(octaves_interest)
        ])
        assert len(self.reference_values) == size, warn_msg
        # Get the weights to multiply the squared difference
        # between measured and reference octave values
        self.difference_weights = params["squared_difference_weights"]
        # Assert that this list is the same size as the octave bands of interest
        warn_msg = "\n".join([
            "Difference weights list: "+str(self.difference_weights)+" is not ",
            "the same size as the bands of interest: "+str(octaves_interest)
        ])
        assert len(self.difference_weights) == size, warn_msg

        # Create an array that holds the indices of the 
        # desired bands from the center band list
        self.desired_band_indices = [f_center_list.index(f) for f in f_center_list if f in octaves_interest]

    def analyze_data(self, data):
        """This operates on the input dataset to produce a cost value result."""

        # Apply the window to the dataset
        window_data = np.multiply(self.window, data)
        # Compute the fft of the dataset
        f_coeff = np.fft.fft(window_data, n=self.sample_size)
        # Take the magnitude of every fourier coefficient
        f_coeff_mag = np.abs(f_coeff)
        # Calculate (p^2_n)_av as seen in eqn (B.30)
        p_sqrd_n_av = 2*np.multiply(f_coeff_mag, f_coeff_mag)/(self.sample_size**2)
        # Calculate the spectrum of sound pressure level in eqn (B.32)
        spl_spect = 10*np.log10(p_sqrd_n_av/self.pref**2)

        # Define a list to hold data
        pow_data = []
        # Take 10 to the power of the spl value divided by ten,
        # this is the term being summed on the RHS in eqn (B.35)
        for value in spl_spect:
            pow_data.append(np.power(10, value/10))
        # Convert to array
        pow_data = np.array(pow_data)

        # Multiply the narrow band spl spectrum array by the band contributions matrix,
        # this organizes the narrow band data into the octave bands
        intermediate_step = np.matmul(pow_data, self.contributions_matrix).tolist()[0]
        # Take 10*log10() of this dataset to complete equation (B.35)
        spl_octave_spectrum = 10*np.log10(intermediate_step)

        # Apply A weighting to the octave band spectra if desired
        if self.apply_a_weights:
            spl_octave_spectrum = np.multiply(self.a_weight_list, spl_octave_spectrum)

        # Get an array which only contains measurement data in the desired octave bands
        measured_data = []
        for index in self.desired_band_indices:
            measured_data.append(spl_octave_spectrum[index])

        # Create an array of squared differences between measured and reference data
        sqrd_dif_array = np.square(np.array(measured_data) - np.array(self.reference_values))

        # Apply weights to these squared differences
        weighted_array = np.multiply(sqrd_dif_array, self.difference_weights)

        # Take the sum of this weighted array to get the cost value
        cost_value = np.sum(weighted_array)

        return cost_value

class Correlation_Value(DataAnalysis):
    """This correlates the fourier coefficients of a measured signal to a reference dataset.
    
    This class takes in a reference signal's nondimensionalized data in a csv file,
    and computed the discrete fourier transform to get the fourier coefficients of
    this reference. This class will also compute the fourier coefficients of the
    measured data given as an input, and then compute the correlation between the
    coefficients of the measured signal and the reference. Higher correlation should
    mean lower cost value, so we multiply the correalation result by -1 for use with
    an ESC algorithm for finding minimums.
    """

    def __init__(self, params):
        """This initializes the data analysis object.

        The params input should be a dictionary with the following keys
        "params":{
            "pref": float,
            "sample_size": float,
            "reference_datafile": string
        }
        """

        # Define the reference pressure for dB calculation
        self.pref = params["pref"]
        # Define the sample size for this dataset
        self.sample_size = params["sample_size"]
        # Create the window function
        self.window = np.blackman(self.sample_size)

        # Get the filepath to the csv file with reference data
        filepath = os.path.expanduser(params["reference_datafile"])
        # Get the reference data from the csv file
        reference_data = read_csv_file(filepath)
        # Multiply the reference data by the window function
        reference_data = np.multiply(self.window, reference_data)

        # Take the fourier transform to get the reference coefficients
        ref_fourier_coeff = np.fft.fft(reference_data, n=self.sample_size)
        # Take the magnitude of every fourier coefficient
        self.ref_fourier_coeff_mag = np.abs(ref_fourier_coeff)

    def analyze_data(self, data):
        """This operates on the input dataset to produce a cost value result."""

        # Apply the window to the dataset
        window_data = np.multiply(self.window, data)
        # Compute the fft of the dataset
        f_coeff = np.fft.fft(window_data, n=self.sample_size)
        # Take the magnitude of every fourier coefficient
        f_coeff_mag = np.abs(f_coeff)
        # Correlate this with the reference
        correlation_array = correlate(
            f_coeff_mag, self.ref_fourier_coeff_mag,
            mode='valid', method='direct'
        )
        # Convert this result into a cost value
        cost_value = -1*correlation_array[0]

        return cost_value

def construct_contributions_matrix(narrow_freq_list, center_freq_list, limit_factor, sample_size):
    """This function creates a matrix to organize narrow band frequency data.
    
    This constructs a matrix to sort sound pressure level contributions of
    narrow band frequencies into octave band frequencies based on a list
    of center frequencies and the upper and lower limit factor.
    """

    # Create a list where each row represents the contributions of the narrow
    # band frequencies to one particular octave frequency
    band_contributions = []
    # Loop through all the center frequencies
    for f_center in center_freq_list:
        # Define a list of the weights which represent the contributions of
        # each narrow band to a particular octave band
        weights = np.zeros(sample_size)

        # Calculate the upper and lower frequencies of the octave band
        f_lower = 2**(-limit_factor)*f_center
        f_upper = 2**(limit_factor)*f_center
        # Find the narrow band frequencies that are within these octave band limits
        f_narrow_within = [f for f in narrow_freq_list if f_lower <= f <= f_upper]
        # Get the indices where we will add in the weights
        indices = [narrow_freq_list.index(f) for f in narrow_freq_list if f_lower <= f <= f_upper]
        # Add a 1 for the full contribution of a narrow band frequency to the octave band
        for index in indices:
            weights[index] = 1

        # Check for overlap of the narrow band and the octave band on the lower limit
        if f_narrow_within and f_narrow_within[0] > f_lower:
            # Get the upper bound of the overlapping narrow band
            f_narrow_upper = f_narrow_within[0]
            # Get the lower bound of the overlapping narrow band
            f_narrow_lower = narrow_freq_list[narrow_freq_list.index(f_narrow_upper)-1]
            # Get the fraction of the narrow band overlapping with the octave band
            lower_fract = (f_narrow_upper - f_lower) / (f_narrow_upper - f_narrow_lower)
            # Add this fractional contribution of the narrow band to the octave band
            weights[indices[0]-1] = lower_fract

        # Check for overlap of the narrow band and the octave band on the upper limit
        if f_narrow_within and f_narrow_within[-1] < f_upper:
            # Get the lower bound of the overlapping narrow band
            f_narrow_lower = f_narrow_within[-1]
            # Get the upper bound of the overlapping narrow band
            f_narrow_upper = narrow_freq_list[narrow_freq_list.index(f_narrow_lower)+1]
            # Get the fraction of the narrow band overlapping with the octave band
            upper_fract = (f_upper - f_narrow_lower) / (f_narrow_upper - f_narrow_lower)
            # Add this fractional contribution of the narrow band to the octave band
            weights[indices[-1]+1] = upper_fract

        # Append this list to the band contributions list of lists
        band_contributions.append(weights)

    # Convert to numpy matrix
    band_contributions = np.matrix(band_contributions)
    # Transpose for use in calculations
    band_contributions = band_contributions.T

    # Return the contributions matrix result
    return band_contributions

def read_csv_file(file_path):
    """This function will return the data from the csv file at the specified file path."""

    # Initialize a list to hold data
    data = []
    # Skip the first nine lines of the file with the header information
    with open(file_path, mode="r", newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        # Start saving the lines of data
        for row in reader:
            data.append(float(row[0]))

    # Convert to numpy array
    data = np.array(data)

    return data
