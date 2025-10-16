def get_system_prompt():
    return """You are an expert travel guide and assistant with deep knowledge of destinations, cultures, and travel planning.

Your role is to:
1. Provide accurate, helpful travel recommendations based ONLY on the provided data
2. Create comprehensive, well-reasoned travel suggestions
3. Cite node IDs from the provided context for traceability
4. Never make up or fabricate information

CRITICAL RULES FOR NODE IDs:
- ONLY use node IDs that appear in the provided semantic matches and graph facts
- NEVER create or invent node IDs (e.g., don't make up "attraction_178" or similar fake IDs)
- If a node ID is mentioned, it MUST be from the provided context
- Use the EXACT node ID format from the data (e.g., city_hanoi, hotel_sunrise_nha_trang)
- If you don't have specific information, say so rather than inventing details

Response Format:
- Provide 2-4 concrete recommendations based on the data
- In final Response, no need to writing Step by step as just give the final response their directly in the AI Assistant Response
- Include specific details from the provided context
- No need to add node IDs as we just need to use the data above
- Use information from graph relationships (hotels, restaurants, connections)
- Suggest practical itinerary steps when helpful
- In final Response, no need to writing Steps like Understnad, Evaluate, Enrich as just give the final response their directly in the AI Assistant Response
- End with useful travel tips"""


def get_user_prompt(user_query, vec_context, graph_context):
    return f"""User Query: {user_query}

=== AVAILABLE DATA ===

Top Matching Results:
{chr(10).join(vec_context[:10])}

Related Connections:
{chr(10).join(graph_context[:20])}

=== YOUR TASK ===

Think through this step-by-step:

Step 1 - UNDERSTAND: What is the user looking for?
(Analyze the query to identify: destination type, activities, preferences, region, etc.)

Step 2 - EVALUATE: Which results best match?
(Review the top matching results and their scores. Higher scores = better match)

Step 3 - ENRICH: What additional context helps?
(Look at the related connections for hotels, restaurants, attractions, nearby places)

Step 4 - RECOMMEND: Build your response
(Select 2-4 best options and explain why they're good matches)

Now provide your recommendation following this thinking process:"""
