## Set-up
1. Install Python3
2. Run `pip3 install -r requirements.txt` (Installs all necessary dependencies for all scripts in this project)

## Running set-up
First, pull up the HemaScoreCard page for your event. Since I'm building this script from Donnybrook 2025, I'll make all examples reference the values there so a reader can easily follow along.

take note of the url: `https://www.hemascorecard.com/infoSummary.php?e=711&t=0&m=0#`

run score_card_extractor.py using `python3 score_card_extractor.py <event number>` and supply the event number which is the queryParamenter e=[VALUE] In donnybrook, it is `e=711`. `python3 score_card_extractor.py 711`

You should then notice the script will parse the HTML for the GoToTournament links, such as `javascript:document.goToTournamentAlt2994.submit();` This is extremely hacky, and prone to break if in the future scorecard changes how they move the hyperlinks from the tournamnet home page to the events.

You will notice a new file created in `data/inputs` named Events_List.csv: `data/inputs/Events_List.csv` In Donnybrook's case this looks like:

```
Tournament_ID,Event_Name
2990,Longsword - Tier 2 Steel
2994,Longsword - Steel
2988,Longsword - Women's Steel
2993,Rapier (Offhand Unknown) - Steel
2992,Smallsword - Steel
2991,Multiple Weapon - Steel
2989,Singlestick - Rattan
2987,Saber - Senior Steel
3091,Armored
```

Then, we will pull the list of matches for these events in `data/inputs/` named `<eventId>-<tournamentId>-Matches.csv` In Donnybrook's case this looks like:

```
Match_ID,Match_Level
333438,0
333439,0
333440,0
333441,0
333442,0
333443,0
333444,0
333445,0
333446,0
332513,0
333462,1
333463,2
333464,2
333466,3
333465,4
```

Then, in `data/inputs/matches` we will pull the individual match data for processing later. For example, the fight for Bronze URG Longsword from Natalie Johanek and Logan Debehnke:

```
fighter1_name,fighter2_name,fighter1_school,fighter2_school,exchange_number,time,color,action,fighter1_score,fighter2_score,raw_title,Match_Level
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,1,0:10,RED,double [0|0],D#1,D#1,0:10 RED double [0|0],5
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,2,0:14,RED,afterblow [2|2],2,2,0:14 RED afterblow [2|2],5
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,3,0:16,RED,double [0|0],D#2,D#2,0:16 RED double [0|0],5
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,4,0:22,BLUE,"clean [3|0], Head",,3,"0:22 BLUE clean [3|0], Head",5
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,5,0:26,RED,"clean [3|0], Torso",3,,"0:26 RED clean [3|0], Torso",5
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,6,0:30,RED,"clean [2|0], Hand",2,,"0:30 RED clean [2|0], Hand",5
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,7,0:38,RED,noExchange [0|0],/,/,0:38 RED noExchange [0|0],5
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,8,0:39,RED,"clean [2|0], Hand",2,,"0:39 RED clean [2|0], Hand",5
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,9,0:51,RED,"afterblow [3|1], Torso",3,1,"0:51 RED afterblow [3|1], Torso",5
Logan Debehnke,Natalie Johanek,Arena Weapon Arts,Arena Weapon Arts,10,0:51,RED,winner [0|0],Win,,0:51 RED winner [0|0],5
```

Finally, in `data/outputs/` we will collate the results of different 'subprocessors' running in `fighter_stats_parser.py`
