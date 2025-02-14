#!/usr/bin/env python

"""This script contains analysis functions that can be used to operate
on input microphone data. Each analysis function must take in an array
of data and output the cost value as a float.
"""

import numpy as np

def calculate_rms_value(data):
    """This function calculates the RMS value then converts to decibels."""

    # Define the reference pressure for air in Pascals
    pref = 20e-6
    # Calculate the RMS value of the data
    rms_value = np.sqrt(np.sum(np.square(data/pref))/len(data))
    # Convert to decibels
    spl_value = 20*np.log10(rms_value)
    # Return the sound pressure level (dB) value
    return spl_value*-1

def calculate_one_third_octave_value(data):
    """This calculates a cost value based on 1/3 octave data.
    
    This function takes in the microphone data and takes the discrete
    fourier transform to get fourier coefficients. With this information
    it then computes the spectrum of the sound pressure level using the
    discrete form of Parseval's theorem, and the reference pressure for
    air. It then organizes this data into 1/3 octave bands and applies
    A weighting. The user can then select their preferred octave bands
    of interest to use to calculate a cost value based on a reference.

    Reference text used when creating this script:
    Salomons, Erik M. Computational atmospheric acoustics.
    Springer Science & Business Media, 2001.

    See the Appendix B.4 section, pages 102 - 108
    """

    # Variable n is the size of the input data,
    # the size of the fft result, and num of freq bins
    n = data.size
    # Create the window function
    window = np.blackman(n)
    # Apply the window to the dataset
    window_data = np.multiply(window, data)
    # Compute the fft of the dataset
    f_coeff = np.fft.fft(window_data, n=n)
    # Take the magnitude of every fourier coefficient
    f_coeff_mag = np.abs(f_coeff)


    # Define the reference pressure for air
    p_ref = 20e-6
    # Define tau, the sample period, based off known sampling frequency
    tau = 1/51200 # in seconds
    # Define the list of narrow band frequencies
    f_narrow_list = np.linspace(0,n/2-1,n/2)/(n*tau)
    # Calculate (p^2_n)_av as seen in eqn (B.30)
    p_sqrd_n_av = 2*np.multiply(f_coeff_mag, f_coeff_mag)/(n**2)
    # Calculate the spectrum of sound pressure level in eqn (B.32)
    spl_spect = 10*np.log10(p_sqrd_n_av/p_ref**2)


    # Define the list of preferred 1/3 octave band center frequencies (in Hz)
    f_center_list = [12.5, 16, 20, 25, 31.25, 40, 50, 63, 80, 100, 125, 160, 200]
    f_center_list = f_center_list + [250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000]
    f_center_list = f_center_list + [2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000, 20000]

    # Define a list to hold results
    spl_octave_spect = []

    # Use the narrow band spectrum information to get the spectrum info for the 1/3 octave bands
    for f_center in f_center_list:
        # Calculate the upper and lower frequencies of the octave band
        f_lower = 2**(-1/6)*f_center
        f_upper = 2**(1/6)*f_center

        # Find the narrow band frequencies that are within these octave band limits
        f_narrow_within = [f for f in f_narrow_list if f_lower <= f <= f_upper]
        # Get the indices of the values we need to pull from the spectrum list
        indices = [f_narrow_list.index(f) for f in f_narrow_list if f_lower <= f <= f_upper]

        # Define variables
        lower_fract = None
        upper_fract = None

        # Check for overlap of the narrow band and the octave band on the lower limit
        if f_narrow_within[0] > f_lower:
            # Get the upper bound of the overlapping narrow band
            f_narrow_upper = f_narrow_within[0]
            # Get the lower bound of the overlapping narrow band
            f_narrow_lower = f_narrow_list[f_narrow_list.index(f_narrow_upper)-1]
            # Get the fraction of the narrow band overlapping with the octave band
            lower_fract = (f_narrow_upper - f_lower) / (f_narrow_upper - f_narrow_lower)

        # Check for overlap of the narrow band and the octave band on the upper limit
        if f_narrow_within[-1] < f_upper:
            # Get the lower bound of the overlapping narrow band
            f_narrow_lower = f_narrow_within[-1]
            # Get the upper bound of the overlapping narrow band
            f_narrow_upper = f_narrow_list[f_narrow_list.index(f_narrow_lower)+1]
            # Get the fraction of the narrow band overlapping with the octave band
            upper_fract = (f_upper - f_narrow_lower) / (f_narrow_upper - f_narrow_lower)

        # Define the cumulative sum for spl value contributions for this octave
        cum_sum = 0
        # Loop over all indices and add the contribution from
        # the narrow band to the octave's spectrum
        for index in indices:
            cum_sum += np.power(10, spl_spect[index]/10)
        # If we had overlap on the lower octave limit
        if lower_fract is not None:
            cum_sum += lower_fract*np.power(10, spl_spect[indices[0]-1]/10)
        # If we had overlap on the upper octave limit
        if upper_fract is not None:
            cum_sum += upper_fract*np.power(10, spl_spect[indices[-1]+1]/10)
        # Calculate the total octave spl value
        octave_spl = 10*np.log10(cum_sum)
        # Append this result to the list
        spl_octave_spect.append(octave_spl)

    # Define the list of A weights for 1/3 octave bands
    a_weight_list = [-63.6, -56.4, -50.4, -44.8, -39.5, -34.5, -30.3, -26.2, -22.4, -19.1, -16.2, -13.2, -10.8]
    a_weight_list = a_weight_list + [-8.7, -6.6, -4.8, -3.2, -1.9, -0.8, 0.0, 0.6, 1.0, 1.2]
    a_weight_list = a_weight_list + [1.3, 1.2, 1.0, 0.6, -0.1, -1.1, -2.5, -4.3, -6.7, -9.3]

    # Apply A weighting to the octave band spectra
    weighted_spect = np.multiply(a_weight_list, spl_octave_spect)

    # Select octaves of interest to pull from the spectrum
    octave_freq_interest = [2000, 4000, 8000]
    # Get the spectra data of interest
    spectra_interest = np.array([x for x in weighted_spect if f_center_list[weighted_spect.index(x)] in octave_freq_interest])

    # Create a reference spl spectra data list
    ref_spectra = np.array([60, 65, 70])
    # Apply weights
    ref_weights = np.array([1, 1, 1])
    # Create the reference array
    ref_array = np.multiply(ref_weights, ref_spectra)

    # Calculate the norm between measured data and reference
    cost_value = -np.linalg.norm(spectra_interest - ref_array)
    # Return this norm as the cost value
    return cost_value

def calculate_octave_value(data):
    """This calculates a cost value based on octave data.
    
    This function takes in the microphone data and takes the discrete
    fourier transform to get fourier coefficients. With this information
    it then computes the spectrum of the sound pressure level using the
    discrete form of Parseval's theorem, and the reference pressure for
    air. It then organizes this data into  octave bands and applies
    A weighting. The user can then select their preferred octave bands
    of interest to use to calculate a cost value based on a reference.

    Reference text used when creating this script:
    Salomons, Erik M. Computational atmospheric acoustics.
    Springer Science & Business Media, 2001.

    See the Appendix B.4 section, pages 102 - 108
    """

    # Variable n is the size of the input data,
    # the size of the fft result, and num of freq bins
    n = data.size
    # Create the window function
    window = np.blackman(n)
    # Apply the window to the dataset
    window_data = np.multiply(window, data)
    # Compute the fft of the dataset
    f_coeff = np.fft.fft(window_data, n=n)
    # Take the magnitude of every fourier coefficient
    f_coeff_mag = np.abs(f_coeff)


    # Define the reference pressure for air
    p_ref = 20e-6
    # Define tau, the sample period, based off known sampling frequency
    tau = 1/51200 # in seconds
    # Define the list of narrow band frequencies
    f_narrow_list = np.linspace(0,n/2-1,n/2)/(n*tau)
    # Calculate (p^2_n)_av as seen in eqn (B.30)
    p_sqrd_n_av = 2*np.multiply(f_coeff_mag, f_coeff_mag)/(n**2)
    # Calculate the spectrum of sound pressure level in eqn (B.32)
    spl_spect = 10*np.log10(p_sqrd_n_av/p_ref**2)


    # Define the list of preferred  octave band center frequencies (in Hz)
    f_center_list = [16, 31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]

    # Define a list to hold results
    spl_octave_spect = []

    # Use the narrow band spectrum information to get the spectrum info for the 1/3 octave bands
    for f_center in f_center_list:
        # Calculate the upper and lower frequencies of the octave band
        f_lower = 2**(-1/2)*f_center
        f_upper = 2**(1/2)*f_center

        # Find the narrow band frequencies that are within these octave band limits
        f_narrow_within = [f for f in f_narrow_list if f_lower <= f <= f_upper]
        # Get the indices of the values we need to pull from the spectrum list
        indices = [f_narrow_list.index(f) for f in f_narrow_list if f_lower <= f <= f_upper]

        # Define variables
        lower_fract = None
        upper_fract = None

        # Check for overlap of the narrow band and the octave band on the lower limit
        if f_narrow_within[0] > f_lower:
            # Get the upper bound of the overlapping narrow band
            f_narrow_upper = f_narrow_within[0]
            # Get the lower bound of the overlapping narrow band
            f_narrow_lower = f_narrow_list[f_narrow_list.index(f_narrow_upper)-1]
            # Get the fraction of the narrow band overlapping with the octave band
            lower_fract = (f_narrow_upper - f_lower) / (f_narrow_upper - f_narrow_lower)

        # Check for overlap of the narrow band and the octave band on the upper limit
        if f_narrow_within[-1] < f_upper:
            # Get the lower bound of the overlapping narrow band
            f_narrow_lower = f_narrow_within[-1]
            # Get the upper bound of the overlapping narrow band
            f_narrow_upper = f_narrow_list[f_narrow_list.index(f_narrow_lower)+1]
            # Get the fraction of the narrow band overlapping with the octave band
            upper_fract = (f_upper - f_narrow_lower) / (f_narrow_upper - f_narrow_lower)

        # Define the cumulative sum for spl value contributions for this octave
        cum_sum = 0
        # Loop over all indices and add the contribution from
        # the narrow band to the octave's spectrum
        for index in indices:
            cum_sum += np.power(10, spl_spect[index]/10)
        # If we had overlap on the lower octave limit
        if lower_fract is not None:
            cum_sum += lower_fract*np.power(10, spl_spect[indices[0]-1]/10)
        # If we had overlap on the upper octave limit
        if upper_fract is not None:
            cum_sum += upper_fract*np.power(10, spl_spect[indices[-1]+1]/10)
        # Calculate the total octave spl value
        octave_spl = 10*np.log10(cum_sum)
        # Append this result to the list
        spl_octave_spect.append(octave_spl)

    # Define the list of A weights for 1/3 octave bands
    a_weight_list = [-56.4, -39.5, -26.2, -16.2, -8.7, -3.2, 0.0, 1.2, 1.0, -1.1, -6.7]

    # Apply A weighting to the octave band spectra
    weighted_spect = np.multiply(a_weight_list, spl_octave_spect)

    # Select octaves of interest to pull from the spectrum
    octave_freq_interest = [2000, 4000, 8000]
    # Get the spectra data of interest
    spectra_interest = np.array([x for x in weighted_spect if f_center_list[weighted_spect.index(x)] in octave_freq_interest])

    # Create a reference spl spectra data list
    ref_spectra = np.array([60, 65, 70])
    # Apply weights
    ref_weights = np.array([1, 1, 1])
    # Create the reference array
    ref_array = np.multiply(ref_weights, ref_spectra)

    # Calculate the norm between measured data and reference
    cost_value = -np.linalg.norm(spectra_interest - ref_array)
    # Return this norm as the cost value
    return cost_value
