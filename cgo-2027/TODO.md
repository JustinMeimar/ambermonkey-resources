
The paper was accepted. There are several things to do. We know that the
artifact evaluation deadline is on Monday, the 16th. I'm not sure when the
deadline for paper revisions would be. In any case, there are several. I   
need to keep strict change logs. Here is what we need to do:

1. Complete the artifact evaluation.
     
- [X] Strip ALL the extraneous scipts and cruft laying around this
      repository. Put necessary scripts into ./scripts and
      have the docker image copy them in. The top-level files should
      be: Dockerfile, README.md, /releases, /scripts and ./reproduce.sh 

- [X] Strip the extraneous artifacts produced: it seems that we include
      a whole bunch of graphs that are not in the final paper.
    
- [ ] Clearly detail the CPU requirements in the README.md.

- [ ] Scrutinize the existence of the ./artifacts directory, adjacent
      to ./artifact-eval, which is the one we care about.

- [ ] Rerun the experiments with `n=1`

- [ ] If we compare against JSc, then we will have to include a JSc
      compressed release and rerun the figure 6 jitless 

2. Update the paper:

- [ ] Baseline and weighted Baseline description.

- [ ] Fix tp6 citation link.
