# Description

This folder contains examples of data analysis config files for various
data analysis methods. Every config file must start with the absolute filepath
to the script the user wants to pull a data analysis object from. The user
must then give the name of that object, and then instantiate it with their
desired parameters. The mic scan executable will parse this configuration
file and instantiate a data analysis object with the desired settings. This
will then be used to operate on input values and calculate cost values based
off of sampled microphone data.
