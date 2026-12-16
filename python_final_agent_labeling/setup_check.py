##############################################################
# One-time setup helper (NOT part of the submission):         #
#   1. downloads CIFAR-10 into ./CIFAR10_data                 #
#   2. checks the AIR API key works and lists the model IDs   #
##############################################################

import os
from torchvision import datasets
from openai import OpenAI

# Download once so the project file can use download=False
datasets.CIFAR10(root='./CIFAR10_data', train=True, download=True)
datasets.CIFAR10(root='./CIFAR10_data', train=False, download=True)
print("CIFAR-10 is in ./CIFAR10_data")

if not os.environ.get("OPENAI_API_KEY"):
    print("OPENAI_API_KEY is not set yet - see PDF page 8, then open a NEW terminal.")
else:
    client = OpenAI()
    print("Models available on AIR:")
    for m in client.models.list():
        print("  ", m.id)
