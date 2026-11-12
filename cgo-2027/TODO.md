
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
    
- [X] Clearly detail the CPU requirements in the README.md.

- [X] Scrutinize the existence of the ./artifacts directory, adjacent
      to ./artifact-eval, which is the one we care about.

- [~] Rerun the experiments with `n=1`

- [ ] If we compare against JSc, then we will have to include a JSc
      compressed release and rerun the figure 6 jitless 

2. Get new numbers:

- PBL v.s AmberMonkey comparisson.
    
    > Should these use the exact same CacheIR corpus? Probably, right? We
      might consider a small section in the evaluation for AmberMonkey v.s
      PBL. It should illustrate the performance difference between
      _interpreting_ v.s _compiling_ CacheIR, with the context that they are
      different interpreters. Thought they are both threaded dispatch goto
      interpreters.

- Add JSC measurement into figure 6 -- the 7-3-jitless experiment. 

    > JSc as a low-level interpreter (LLInt?), that can serve as the JITless
      base. Then we can use their default interpreter at the baseline. Do we
      need to build it ourselves? Or can we just download an x86 binary from
      somewhere. That would be nice.

Keep in mind now: we should run all the new experiments _inside the artifact
eval_, such that completing the experiment automatically extends the A.E. 
We can add a new fossil for the CacheIR comp and extend the 7-3-jitless for
JSC.


3. Update the paper:

- [ ] Baseline and weighted Baseline description.

- [ ] Fix tp6 citation link.

- [ ] 
