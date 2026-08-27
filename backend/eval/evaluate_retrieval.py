"""
Retrieval Evaluation Benchmark Harness.
Measures Hit Rate @ K (Hit@1, Hit@3, Hit@5), Mean Reciprocal Rank (MRR), and Grounded Precision
over representative product and growth evaluation questions.
"""
import argparse
import logging
import sys
from typing import Any, Dict, List, Optional
from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.eval.dataset import EVALUATION_DATASET
from backend.models.models import TranscriptDocument, TranscriptChunk
from backend.retrieval.chunker import TranscriptChunker
from backend.retrieval.embedder import BaseEmbedder, get_embedder
from backend.retrieval.retriever import Retriever

logger = logging.getLogger("backend.eval.evaluate_retrieval")


def seed_evaluation_sample_corpus(repository: TranscriptRepository, embedder: BaseEmbedder):
    """
    Seeds a representative set of podcast episodes into the repository to enable evaluation benchmarks.
    """
    sample_episodes = [
        {
            "id": "doc_casey",
            "episode_id": "ep-casey-winters",
            "episode_title": "Growth Loops, Retention, and Why Funnels Are Dead",
            "guest": "Casey Winters",
            "source_url": "https://www.lennysnewsletter.com/p/casey-winters",
            "content": (
                "Casey Winters: Traditional acquisition funnels treat users as a linear, one-way stream from acquisition "
                "to conversion. But high growth companies are built on growth loops. A growth loop is a closed system where "
                "the output from one cohort of users is reinvested into acquiring or retaining the next cohort. For example, "
                "user-generated content loops in Pinterest or viral invite loops in consumer apps. Retention is the bedrock "
                "of any sustainable growth loop."
            ),
        },
        {
            "id": "doc_chesky",
            "episode_id": "ep-brian-chesky",
            "episode_title": "Designing Airbnb, Founder Mode, and the Product Culture",
            "guest": "Brian Chesky",
            "source_url": "https://www.lennysnewsletter.com/p/brian-chesky",
            "content": (
                "Brian Chesky: In founder mode, you do not manage people through layers of delegation and hands-off roadmaps. "
                "You stay deeply engaged in the details of the product experience, the design, and the customer journey. "
                "At Airbnb, we got rid of traditional product management silos and unified product management with product marketing "
                "and design to craft unforgettable end-to-end user experiences."
            ),
        },
        {
            "id": "doc_verna",
            "episode_id": "ep-elena-verna",
            "episode_title": "The Masterclass on Product-Led Growth (PLG) and B2B Monetization",
            "guest": "Elena Verna",
            "source_url": "https://www.lennysnewsletter.com/p/elena-verna",
            "content": (
                "Elena Verna: Product-Led Growth (PLG) is a go-to-market strategy where user acquisition, retention, and monetization "
                "are driven primarily by the product itself. Self-serve onboarding must deliver immediate time-to-value before asking "
                "for a credit card. Product-led sales then layers top-down enterprise expansion onto existing bottom-up usage."
            ),
        },
        {
            "id": "doc_doshi",
            "episode_id": "ep-shreyas-doshi",
            "episode_title": "The LNO Framework, High-Leverage PMing, and Good vs Great Product Leaders",
            "guest": "Shreyas Doshi",
            "source_url": "https://www.lennysnewsletter.com/p/shreyas-doshi",
            "content": (
                "Shreyas Doshi: The LNO framework categorizes your PM tasks into Leverage, Neutral, and Overhead. "
                "Leverage tasks (L) have a 10x multiplier on business or product outcomes—you must pour your absolute best craft into them. "
                "Neutral tasks (N) have linear return—do them well and quickly. Overhead tasks (O) are necessary administrative burdens—"
                "do them minimally or eliminate them entirely to preserve energy for high-leverage work."
            ),
        },
        {
            "id": "doc_cagan",
            "episode_id": "ep-marty-cagan",
            "episode_title": "Empowered Product Teams vs Feature Factories",
            "guest": "Marty Cagan",
            "source_url": "https://www.lennysnewsletter.com/p/marty-cagan",
            "content": (
                "Marty Cagan: The difference between a feature factory and an empowered product team is that empowered teams are given "
                "problems to solve and business outcomes to achieve, rather than a list of features to build on a roadmap. "
                "Product discovery is about tackling value risk, usability risk, feasibility risk, and business viability risk together."
            ),
        },
        {
            "id": "doc_ramanujam",
            "episode_id": "ep-madhavan-ramanujam",
            "episode_title": "Monetizing Innovation, Pricing Strategy, and Willingness to Pay",
            "guest": "Madhavan Ramanujam",
            "source_url": "https://www.lennysnewsletter.com/p/madhavan-ramanujam",
            "content": (
                "Madhavan Ramanujam: The number one reason new products fail is because companies build first and think about pricing last. "
                "You must design the product around the price and measure willingness to pay before writing a single line of code. "
                "Segment your customers based on their willingness to pay and construct tiered packaging that captures maximum value."
            ),
        },
        {
            "id": "doc_bier",
            "episode_id": "ep-nikita-bier",
            "episode_title": "Building Viral Consumer Apps and Winning App Store Distribution",
            "guest": "Nikita Bier",
            "source_url": "https://www.lennysnewsletter.com/p/nikita-bier",
            "content": (
                "Nikita Bier: To build viral consumer apps like tbh and Gas, you have to optimize every single friction point in the invite loop. "
                "Make the invitation feel personal, flattering, and socially rewarding. Address the viral multiplier k-factor by engineering "
                "contact sync flows that turn every active user into multiple new installs within the first 60 seconds of onboarding."
            ),
        },
        {
            "id": "doc_vohra",
            "episode_id": "ep-rahul-vohra",
            "episode_title": "The Product-Market Fit Engine and Building Superhuman",
            "guest": "Rahul Vohra",
            "source_url": "https://www.lennysnewsletter.com/p/rahul-vohra",
            "content": (
                "Rahul Vohra: We developed the Product-Market Fit Engine at Superhuman using Sean Ellis's survey question: "
                "'How would you feel if you could no longer use Superhuman?' If 40% or more say 'very disappointed', you have PMF. "
                "We doubled down on what our most enthusiastic users loved and addressed the specific blockers holding back the on-the-fence users."
            ),
        },
        {
            "id": "doc_torres",
            "episode_id": "ep-teresa-torres",
            "episode_title": "Continuous Discovery Habits and Opportunity Solution Trees",
            "guest": "Teresa Torres",
            "source_url": "https://www.lennysnewsletter.com/p/teresa-torres",
            "content": (
                "Teresa Torres: Continuous discovery means product trios conduct weekly customer interviews rather than doing big, infrequent research projects. "
                "Use the Opportunity Solution Tree to map desired business outcomes to customer opportunities, and then test small, fast assumptions "
                "against multiple candidate solutions before building."
            ),
        },
        {
            "id": "doc_hockenmaier",
            "episode_id": "ep-dan-hockenmaier",
            "episode_title": "Marketplace Liquidity, Supply & Demand Balance, and Network Effects",
            "guest": "Dan Hockenmaier",
            "source_url": "https://www.lennysnewsletter.com/p/dan-hockenmaier",
            "content": (
                "Dan Hockenmaier: The health of any marketplace is determined by liquidity, not just GMV. Liquidity is the probability that a buyer "
                "finds what they want and a seller makes a transaction in a reasonable timeframe. You must measure search-to-fill rates and match supply "
                "and demand in tightly constrained local geographies or categories first."
            ),
        },
        {
            "id": "doc_dunford",
            "episode_id": "ep-april-dunford",
            "episode_title": "Obviously Awesome: How to Nail Product Positioning and Win Category Battles",
            "guest": "April Dunford",
            "source_url": "https://www.lennysnewsletter.com/p/april-dunford",
            "content": (
                "April Dunford: Product positioning defines the context in which your product is evaluated by buyers. "
                "Start with competitive alternatives: what would customers do if you did not exist? Then identify your differentiated capabilities, "
                "the value they create, and the target market segment that cares most about that unique value."
            ),
        },
        {
            "id": "doc_kazanjy",
            "episode_id": "ep-pete-kazanjy",
            "episode_title": "Founding Sales: The Guide to Early B2B Outbound and Sales Pipeline",
            "guest": "Pete Kazanjy",
            "source_url": "https://www.lennysnewsletter.com/p/pete-kazanjy",
            "content": (
                "Pete Kazanjy: In early-stage B2B startups, founders must do founder-led sales before hiring account executives. "
                "You build outbound pipeline by defining your Ideal Customer Profile (ICP), running targeted email outreach with personalized pain points, "
                "and structuring disco calls to diagnose customer problems rather than pitching product features."
            ),
        },
        {
            "id": "doc_kohavi",
            "episode_id": "ep-ronny-kohavi",
            "episode_title": "Trustworthy Online Controlled Experiments and A/B Testing Pitfalls",
            "guest": "Ronny Kohavi",
            "source_url": "https://www.lennysnewsletter.com/p/ronny-kohavi",
            "content": (
                "Ronny Kohavi: Most ideas fail—between 60% and 90% of tested product features at Google, Microsoft, and Amazon fail to move their target metric. "
                "Twyman's law states that any figure or metric that looks unusually interesting or different is usually wrong due to logging errors. "
                "Run A/A tests and Sample Ratio Mismatch (SRM) checks before trusting any experimental result."
            ),
        },
        {
            "id": "doc_zhuo",
            "episode_id": "ep-julie-zhuo",
            "episode_title": "The Making of a Manager, Product Design, and Scaling Product Teams",
            "guest": "Julie Zhuo",
            "source_url": "https://www.lennysnewsletter.com/p/julie-zhuo",
            "content": (
                "Julie Zhuo: Great product leaders understand that consumer product roadmaps require deep empathy for human psychology and emotional resonance, "
                "whereas enterprise roadmaps must balance usability with governance, compliance, and ROI for business decision-makers. "
                "Management is fundamentally about getting better outcomes from a group of people working together."
            ),
        },
        {
            "id": "doc_evans",
            "episode_id": "ep-ethan-evans",
            "episode_title": "Breaking into Executive Leadership and the Path to VP/CPO",
            "guest": "Ethan Evans",
            "source_url": "https://www.lennysnewsletter.com/p/ethan-evans",
            "content": (
                "Ethan Evans: Getting promoted to VP or executive leadership at companies like Amazon is not about working more hours. "
                "It requires shifting from tactical execution to organizational leverage: building leaders, setting multi-year strategic visions, "
                "and mastering executive communication. You must show you can handle ambiguous, high-consequence decisions under uncertainty."
            ),
        },
        {
            "id": "doc_moesta",
            "episode_id": "ep-bob-moesta",
            "episode_title": "Jobs to Be Done (JTBD) Theory, Demand-Side Innovation, and Switching Behavior",
            "guest": "Bob Moesta",
            "source_url": "https://www.lennysnewsletter.com/p/bob-moesta",
            "content": (
                "Bob Moesta: People don't buy products; they hire them to make progress in their lives. "
                "The four forces of progress govern every purchase decision: the Push of current struggles, the Pull of the new solution, "
                "balanced against the Anxiety of the unknown and the Habit of the present. To cause a switch, Push and Pull must overcome Anxiety and Habit."
            ),
        },
        {
            "id": "doc_rajaram",
            "episode_id": "ep-gokul-rajaram",
            "episode_title": "SPARC Framework, Hiring Top PMs, and Product Board Advisory",
            "guest": "Gokul Rajaram",
            "source_url": "https://www.lennysnewsletter.com/p/gokul-rajaram",
            "content": (
                "Gokul Rajaram: When evaluating top product management candidates, look for exceptional customer empathy, crisp communication, "
                "intellectual curiosity, and relentless execution speed. In interviews, test whether the candidate can distill complex problems into simple, "
                "actionable frameworks rather than hiding behind jargon."
            ),
        },
        {
            "id": "doc_liu",
            "episode_id": "ep-deb-liu",
            "episode_title": "Take Back Your Power, Building Marketplaces, and Organizational Alignment",
            "guest": "Deb Liu",
            "source_url": "https://www.lennysnewsletter.com/p/deb-liu",
            "content": (
                "Deb Liu: Navigating organizational politics and cross-functional alignment is a fundamental product leadership skill. "
                "Build alliances before you need them, listen deeply to stakeholder incentives, and ground disagreements in shared customer data "
                "rather than personal opinions."
            ),
        },
        {
            "id": "doc_butterfield",
            "episode_id": "ep-stewart-butterfield",
            "episode_title": "The Slack Story, Building Organizational Cadence, and Product Craft",
            "guest": "Stewart Butterfield",
            "source_url": "https://www.lennysnewsletter.com/p/stewart-butterfield",
            "content": (
                "Stewart Butterfield: Slack succeeded because of extreme attention to detail and product craft—the sound of a notification, "
                "the speed of message delivery, and the feeling of seamless team connection. Transparent, asynchronous channel-based communication "
                "allows teams to align rapidly without synchronous meeting fatigue."
            ),
        },
        {
            "id": "doc_balfour",
            "episode_id": "ep-brian-balfour",
            "episode_title": "Four Fits Framework: Product-Market, Market-Product, Channel-Model Fit",
            "guest": "Brian Balfour",
            "source_url": "https://www.lennysnewsletter.com/p/brian-balfour",
            "content": (
                "Brian Balfour: Product-market fit is not a single milestone. Sustainable growth requires alignment across Four Fits: "
                "Market-Product Fit, Product-Channel Fit, Channel-Model Fit, and Model-Market Fit. You cannot design channels around your product; "
                "you must design your product to fit the distribution channel (e.g. SEO, viral loops, or paid acquisition)."
            ),
        },
    ]

    chunker = TranscriptChunker(chunk_size=150, chunk_overlap=30)

    for item in sample_episodes:
        doc = TranscriptDocument(
            document_id=item["id"],
            episode_id=item["episode_id"],
            episode_title=item["episode_title"],
            guest=item["guest"],
            source_url=item["source_url"],
            raw_content=item["content"],
            cleaned_content=item["content"],
            content_hash=f"hash_{item['id']}",
            metadata={"guest": item["guest"], "topics": ["Product", "Growth"]},
        )
        repository.upsert_document(doc)
        chunks = chunker.chunk_document(doc)
        # Generate embeddings
        for chk in chunks:
            chk.embedding = embedder.embed_text(chk.content)
        repository.insert_chunks(chunks)


def evaluate_retrieval(
    retriever: Retriever,
    dataset: List[Dict[str, Any]],
    k_list: List[int] = [1, 3, 5],
) -> Dict[str, Any]:
    """
    Evaluates retrieval performance across the benchmark dataset.
    
    Computes:
    - Hit@K for each K in k_list (percentage of queries where expected guest or keyword is retrieved in top K)
    - Mean Reciprocal Rank (MRR)
    - Grounded Precision (fraction of retrieved chunks matching expected guest or topic keywords)
    """
    total_queries = len(dataset)
    if total_queries == 0:
        return {"error": "Empty dataset"}

    hits_at_k = {k: 0 for k in k_list}
    reciprocal_ranks = []
    precision_scores = []
    query_eval_results = []

    for item in dataset:
        qid = item["id"]
        question = item["question"]
        expected_guest = item.get("expected_guest", "").lower()
        keywords = [k.lower() for k in item.get("keywords", [])]

        max_k = max(k_list)
        results = retriever.retrieve(query=question, top_k=max_k, relevance_threshold=0.0)

        # Check hits
        first_hit_rank: Optional[int] = None
        matched_chunks_count = 0

        for rank, res in enumerate(results, 1):
            guest_match = expected_guest and expected_guest in res.guest.lower()
            keyword_match = any(kw in res.content.lower() or kw in res.episode_title.lower() for kw in keywords)
            is_relevant = guest_match or keyword_match

            if is_relevant:
                matched_chunks_count += 1
                if first_hit_rank is None:
                    first_hit_rank = rank

        # Update Hits @ K
        for k in k_list:
            if first_hit_rank is not None and first_hit_rank <= k:
                hits_at_k[k] += 1

        # Update MRR
        rr = (1.0 / first_hit_rank) if first_hit_rank is not None else 0.0
        reciprocal_ranks.append(rr)

        # Precision for this query
        precision = (matched_chunks_count / len(results)) if results else 0.0
        precision_scores.append(precision)

        query_eval_results.append({
            "id": qid,
            "question": question,
            "expected_guest": item.get("expected_guest"),
            "first_hit_rank": first_hit_rank,
            "retrieved_count": len(results),
            "top_retrieved_guest": results[0].guest if results else None,
            "top_relevance_score": round(results[0].similarity_score, 3) if results else 0.0,
            "hit_at_1": first_hit_rank == 1,
            "hit_at_3": first_hit_rank is not None and first_hit_rank <= 3,
            "hit_at_5": first_hit_rank is not None and first_hit_rank <= 5,
        })

    mrr = sum(reciprocal_ranks) / total_queries
    mean_precision = sum(precision_scores) / total_queries

    metrics = {
        "total_queries": total_queries,
        "hit_rate_at_1": round(hits_at_k[1] / total_queries, 4),
        "hit_rate_at_3": round(hits_at_k[3] / total_queries, 4),
        "hit_rate_at_5": round(hits_at_k[5] / total_queries, 4),
        "mean_reciprocal_rank": round(mrr, 4),
        "mean_precision": round(mean_precision, 4),
        "query_results": query_eval_results,
    }

    return metrics


def print_evaluation_report(metrics: Dict[str, Any]):
    """Prints a structured ASCII report of the evaluation metrics."""
    print("=" * 78)
    print(" LENNY GROWTH ASSISTANT — RETRIEVAL EVALUATION BENCHMARK")
    print("=" * 78)
    print(f"Total Benchmark Queries : {metrics['total_queries']}")
    print(f"Hit Rate @ 1 (Hit@1)    : {metrics['hit_rate_at_1'] * 100:.1f}%")
    print(f"Hit Rate @ 3 (Hit@3)    : {metrics['hit_rate_at_3'] * 100:.1f}%")
    print(f"Hit Rate @ 5 (Hit@5)    : {metrics['hit_rate_at_5'] * 100:.1f}%")
    print(f"Mean Reciprocal Rank    : {metrics['mean_reciprocal_rank']:.4f}")
    print(f"Mean Precision          : {metrics['mean_precision'] * 100:.1f}%")
    print("-" * 78)
    print(f"{'ID':<8} | {'Top Match Guest':<22} | {'Rank':<6} | {'Hit@3':<6} | {'Score':<6} | {'Status'}")
    print("-" * 78)
    for q in metrics["query_results"]:
        status = "✅ HIT" if q["first_hit_rank"] is not None and q["first_hit_rank"] <= 3 else "❌ MISS"
        rank_str = str(q["first_hit_rank"]) if q["first_hit_rank"] else "-"
        guest_str = (q["top_retrieved_guest"] or "None")[:21]
        print(f"{q['id']:<8} | {guest_str:<22} | {rank_str:<6} | {str(q['hit_at_3']):<6} | {q['top_relevance_score']:<6.3f} | {status}")
    print("=" * 78)


def main():
    parser = argparse.ArgumentParser(description="Evaluate retrieval hit rate on Lenny's Podcast questions.")
    parser.add_argument("--seed-sample", action="store_true", default=True, help="Seed sample corpus if database is empty")
    args = parser.parse_args()

    # Use in-memory or standard connection for benchmark
    db = DatabaseConnection(":memory:")
    apply_migrations(db)
    repository = TranscriptRepository(db)
    embedder = get_embedder("deterministic")

    seed_evaluation_sample_corpus(repository, embedder)

    retriever = Retriever(repository=repository, embedder=embedder, top_k=5, relevance_threshold=0.0)
    metrics = evaluate_retrieval(retriever, EVALUATION_DATASET)
    print_evaluation_report(metrics)


if __name__ == "__main__":
    main()
