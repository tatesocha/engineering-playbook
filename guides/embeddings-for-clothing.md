# Embeddings and loss for clothing: a primer

How to turn garment photos and descriptions into vectors, search them, and train them so that "same item" and "goes together" come out close. Written for an engineer building search or matching over a wardrobe or a catalog.

Date reflected: 11 December 2026. Every claim about a model or method links to its paper.

## Embeddings

An embedding is a fixed-length vector a model produces for an input: one vector per photo, one per text. Inputs the model treats as similar get vectors that point the same way.

- **Similarity** is the cosine of the angle between two vectors. Normalize every vector to length 1 when you store it, and cosine similarity becomes a dot product.
- **Search** is "find the stored vectors with the highest dot product against this query vector".
- **A vector is only comparable to vectors from the same model and version.** Store the model id and version with every vector, and re-embed the whole set when the model changes.

## Encoders that work on clothing

| Kind | Example | Gives you | Use it for |
|---|---|---|---|
| Image-text contrastive | CLIP ([Radford et al., 2021](https://arxiv.org/abs/2103.00020)), SigLIP ([Zhai et al., 2023](https://arxiv.org/abs/2303.15343)) | Images and text in one space, so a text query ("red linen midi dress") searches photos with no training | Text search, attribute tagging by comparing a photo to a list of label texts |
| Self-supervised image only | DINOv2 ([Oquab et al., 2023](https://arxiv.org/abs/2304.07193)) | Image features trained without labels or captions; no text side | Finding the same garment across photos, near-duplicate detection |
| Domain-tuned image-text | FashionCLIP ([Chia et al., 2022](https://arxiv.org/abs/2204.03972)), CLIP further trained on fashion product images and their descriptions | The same interface as CLIP, adapted to fashion vocabulary | A stronger starting point than general CLIP for fashion text queries; measure it on your own data before assuming it wins |

Start with an off-the-shelf encoder and measure it. Train only when the measurement says the pretrained vectors miss something you need.

## Search

1. **Exact search first.** A matrix multiply of the normalized query against every stored vector gives the true top results. It is the reference every faster method is measured against.
2. **Approximate indexes when the set is large:** FAISS ([Johnson et al., 2017](https://arxiv.org/abs/1702.08734)) or a database vector index (for example pgvector's HNSW). These trade a little accuracy for speed.
3. **Measure the index against exact search** on a sample of queries: the fraction of exact top-k results the index also returns. An index setting is a tuning choice, and this number is how you tune it.

## Loss: what training pushes on

Training minimizes a loss. For embeddings the loss is built so that it goes down when matching pairs score higher than non-matching pairs. "Maximizing agreement" on matching pairs and "minimizing the loss" describe the same training.

**Softmax contrastive loss (InfoNCE, used by CLIP).** Take a batch of N matching pairs, for example N photos and their N descriptions. Score every photo against every description. For each photo, the loss is cross-entropy where the correct answer is its own description and the other N−1 are wrong answers; the same runs in the text-to-image direction ([van den Oord et al., 2018](https://arxiv.org/abs/1807.03748); [Radford et al., 2021](https://arxiv.org/abs/2103.00020)). A temperature parameter sets how sharply the softmax separates scores. Every other item in the batch serves as a negative, so larger batches give more negatives per step.

**Sigmoid loss (SigLIP).** Each photo-text pair in the batch gets its own binary label (match or not) and its own logistic loss. There is no softmax over the whole batch, which removes the need to normalize across all pairs at once ([Zhai et al., 2023](https://arxiv.org/abs/2303.15343)).

**Triplet loss.** For an anchor *a*, a positive *p* (same item, or a piece that goes with it) and a negative *n*:

```text
loss = max(0, d(a, p) − d(a, n) + margin)
```

The loss is zero once the negative is farther than the positive by at least the margin. Most random negatives are already far enough and teach nothing, so the choice of negatives decides whether training moves. FaceNet trains on semi-hard negatives, those farther than the positive but inside the margin ([Schroff et al., 2015](https://arxiv.org/abs/1503.03832)). Batch-hard mining picks the hardest positive and negative for each anchor within the batch ([Hermans et al., 2017](https://arxiv.org/abs/1703.07737)).

## "Same item" and "goes together" are different relations

- **Same item** (instance retrieval): a phone photo of a garment and the product photo of the same garment should be neighbours. The DeepFashion consumer-to-shop benchmark is built for this ([Liu et al., 2016](https://openaccess.thecvf.com/content_cvpr_2016/html/Liu_DeepFashion_Powering_Robust_CVPR_2016_paper.html)).
- **Goes together** (compatibility): a top and the trousers it is worn with should score high, though they look nothing alike. One shared space for this breaks down: if a top must sit close to both a skirt and a pair of trousers, the skirt and the trousers are pulled close to each other too. Type-aware embeddings fix this by comparing items in a subspace chosen by the pair of categories (top with bottom, top with shoes) ([Vasileva et al., 2018](https://arxiv.org/abs/1803.09196)).

Decide which relation each feature needs before building pairs. A model trained for one does not serve the other.

## Setting one up, step by step

1. **Write the task and the metric first.** For example: "Given a user's photo of a garment, the same garment's catalog photo is in the top 5 results", measured as recall@5 on a held-out set. A model change ships only if this number improves.
2. **Collect and clean the images.** Crop to the garment where you can (a garment detector or segmentation mask), because background and lighting otherwise end up in the vector. Keep the original photo too.
3. **Split by item, not by photo.** All photos of one garment, one listing, or one user's upload go into the same split. Then remove near-duplicates across splits (perceptual hashes, or embedding similarity above a threshold), because a near-copy in both train and test makes the test score measure memory ([Barz and Denzler, 2020](https://arxiv.org/abs/1902.00423)).
4. **Measure the off-the-shelf baseline.** Embed the held-out set with a pretrained encoder, run exact search, and record recall@k per category. Many features stop here.
5. **Build pairs for what the baseline misses.** Positives: two photos of the same item (same item), or items worn together in one outfit (goes together). Negatives: the rest of the batch, plus hard negatives from the same category and colour, because those are the mistakes users see.
6. **Fine-tune small first.** Train a projection head on frozen encoder outputs before unfreezing the encoder. It is cheaper, harder to break, and shows whether the data carries the signal at all.
7. **Evaluate on the held-out set** with the same metric as the baseline, sliced by category, photo source (phone or studio), and lighting. A gain overall that hides a loss in one slice is a regression for those users.
8. **Serve with the version attached.** Store vectors normalized, with the model version. Re-embed everything on a model change, and switch the index over only once the new vectors are complete, so queries never mix two models.
9. **Watch it after release.** Log what users pick from results (the item they open or save) as a quality signal, and recompute recall@k on fresh held-out data on a schedule.

## Failure cases

| Failure | What you see | Check |
|---|---|---|
| Background and lighting in the vector | Results match the room or the light, not the garment | Swap backgrounds on a test sample and see whether neighbours change. Models trained on natural images rely on backgrounds measurably ([Xiao et al., 2020](https://arxiv.org/abs/2006.09994)) |
| Near-duplicates across splits | Test scores far above what users experience | Dedupe across splits (step 3) and re-measure |
| Mixed model versions in one index | Search quality drops after a partial re-embed | Every vector carries its model version; the index serves one version |
| Text queries the encoder has not seen | Brand names, slang, or non-English terms return noise | Test a list of real user queries per release |
| "Goes together" trained in one shared space | Items of the same type cluster with everything | Use category-pair subspaces (type-aware embeddings) |

## Sources

- Radford et al., 2021. Learning Transferable Visual Models From Natural Language Supervision (CLIP). https://arxiv.org/abs/2103.00020
- Zhai et al., 2023. Sigmoid Loss for Language Image Pre-Training (SigLIP). https://arxiv.org/abs/2303.15343
- Oquab et al., 2023. DINOv2: Learning Robust Visual Features without Supervision. https://arxiv.org/abs/2304.07193
- Chia et al., 2022. Contrastive language and vision learning of general fashion concepts (FashionCLIP). https://arxiv.org/abs/2204.03972
- van den Oord et al., 2018. Representation Learning with Contrastive Predictive Coding (InfoNCE). https://arxiv.org/abs/1807.03748
- Schroff et al., 2015. FaceNet: A Unified Embedding for Face Recognition and Clustering. https://arxiv.org/abs/1503.03832
- Hermans et al., 2017. In Defense of the Triplet Loss for Person Re-Identification. https://arxiv.org/abs/1703.07737
- Liu et al., 2016. DeepFashion: Powering Robust Clothes Recognition and Retrieval with Rich Annotations. https://openaccess.thecvf.com/content_cvpr_2016/html/Liu_DeepFashion_Powering_Robust_CVPR_2016_paper.html
- Vasileva et al., 2018. Learning Type-Aware Embeddings for Fashion Compatibility. https://arxiv.org/abs/1803.09196
- Johnson et al., 2017. Billion-scale similarity search with GPUs (FAISS). https://arxiv.org/abs/1702.08734
- Barz and Denzler, 2020. Do We Train on Test Data? Purging CIFAR of Near-Duplicates. https://arxiv.org/abs/1902.00423
- Xiao et al., 2020. Noise or Signal: The Role of Image Backgrounds in Object Recognition. https://arxiv.org/abs/2006.09994
