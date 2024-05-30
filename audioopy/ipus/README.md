## The search for IPUs

### Definition

IPUs - Inter-Pausal Units, are defined as sounding segments surrounded by silent pauses of more than X ms. 

They are time-aligned on the speech signal. IPUs are widely used for large corpora in order to facilitate speech alignments and for the analyses of speech, like prosod

The search for IPUs is performed on a channel of a WAV audio file.

### Overview of the detection method

#### Evaluation of a threshold value

At a first stage, the search for IPUs method estimates the RMS - Root-Mean Square, value of each fragment of the channel. The duration of these fragment windows is fixed by default to 20 ms.
The statistical distribution of the obtained RMS values is then analyzed to estimate automatically the most relevant RMS threshold Θ.
This automatically fixed value may not be appropriate on some recordings, particularly if they are of low-quality. It can then optionally be fixed manually.

#### Get silence vs sounding fragment intervals

The RMS of each fragment window is compared to the threshold Θ and the windows below and above the threshold are identified respectively as silence and sounding. The neighboring silent and neighboring sounding windows are grouped into intervals.
Because **the focus of the search is on the sounding segments**, the resulting silent intervals with a too small duration are removed first.

The minimum duration of a sounding segment is fixed to 200 ms by default. Usual values:

- 200 ms French language; 
- 250 ms for English language.

#### Construction of the IPUs

It re-groups neighboring sounding intervals that resulted because of the removal of the too short silence. The new resulting sounding intervals with a too small duration are removed. This minimum duration is fixed to 300 ms by default. This value has  to be adapted to the recording conditions and the speech style. Usual values are:

- 300ms for read speech;
- 100ms for conversational speech.

The algorithm finally re-groups neighboring silent intervals that resulted because of the removal of the too short sounding ones. It then makes the IPUs we searched for. Silent intervals are marked with the symbol ’#’ and IPUs are marked with ’ipus_’ followed by its number.

### The algorithm and its settings in a nutshell

1. fix a window length to estimate RMS (default is 20 ms);
2. estimate RMS values on the windows and their statistical distribution;
3. fix automatically a threshold value to mark windows as sounding or silent - this value can be fixed manually if necessary;
4. fix a minimum duration for silences and remove too short silent intervals, default is 200 ms;
5. fix a minimum duration for IPUs and remove too short sounding intervals, default is 300 ms;
6. tag the resulting intervals with # or ipu_i.

### Optional settings

From our experience of distributing this tool, we received users’ feedback. They allowed us to improve the values to be fixed by default this paper mentioned previously. These feedbacks also resulted in adding the following two options:

- move systematically the boundary of the beginning of all IPUs (default is 20 ms);
- move systematically the boundary of the end of all IPUs (default is 20 ms).


## References

You are invited to cite one of the following references if you use this program in your research experiments.

They give details about the algorithm and the evaluations:

> Brigitte Bigi, Béatrice Priego-Valverde (2019). 
> Search for Inter-Pausal Units: application to Cheese! corpus. 
> 9th Language & Technology Conference: Human Language Technologies as a 
> Challenge for Computer Science and Linguistics, Poznań, Poland. pp.289-293.
<https://hal.science/hal-02428485>

> Brigitte Bigi, Béatrice Priego-Valverde (2022).
> The automatic search for sounding segments of SPPAS: application to Cheese! corpus.
> Human Language Technology. Challenges for Computer Science and Linguistics, LNAI,
> LNCS 13212, pp. 16-27.
<https://hal.archives-ouvertes.fr/hal-03697808>

