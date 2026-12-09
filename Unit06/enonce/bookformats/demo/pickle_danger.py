"""Checkpoint 5 - why you must NEVER unpickle data you did not create yourself.

pickle stores "how to rebuild the object". __reduce__ lets an object choose ANY
function to call when it is loaded. Here it is a harmless print();
an attacker would use os.system(...).

Run:  python demo/pickle_danger.py
"""
import pickle


class Innocent:
    def __reduce__(self):
        message = "!!! Code executed during pickle.loads() - could have been 'rm -rf' !!!"
        return (print, (message,))


payload = pickle.dumps(Innocent())          # what an attacker would send you (bytes)
print("payload:", payload[:60], "...")
print("now calling pickle.loads(payload):")
pickle.loads(payload)                       # -> runs print() : arbitrary code execution
